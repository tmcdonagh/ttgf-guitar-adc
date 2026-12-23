# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""Clock generator tests (Plan 2 Task 7). Limits: analog/specs.yaml clockgen.*, ruling R16.

    .venv/bin/pytest analog/blocks/test_clockgen.py -q
    .venv/bin/python analog/blocks/test_clockgen.py      -> analog/results/clockgen.txt

Measurement points (specs.yaml clockgen comment, R16), with f = clockgen.strict_frac:
- a TG is strictly OFF once en < f VDD and enb > (1 - f) VDD (the later crossing);
- it strictly STARTS turning on at the first of en > f VDD or enb < (1 - f) VDD;
- it strictly STARTS turning off at the first of en < (1 - f) VDD or enb > f VDD;
- at 50 %: a TG conducts while either half does, so it is ON from the first en / enb
  crossing of VDD / 2 and OFF only after the later one.

Quantities, for both edges (phase 1 -> 2 and 2 -> 1):
- nonoverlap: from the strict OFF of the outgoing delayed phase (p1d) to the strict
  START-ON of the incoming phases (earliest of p2 / p2d). 50 % version: 50 % OFF -> 50 % ON.
- advance: from the strict OFF of the early phase (p1) to the strict START-OFF of its delayed
  phase (p1d). 50 % version: 50 % OFF p1 -> 50 % OFF p1d.
- charge-transfer window (ruling R21; the binding check): the time BOTH phases of a pair
  (p2 / p2d, and p1 / p1d) conduct, from the later 50 % ON to the earlier 50 % OFF, >=
  clockgen.window_ns_min and >= ota1.settle_half_bias_ns_max + clockgen.window_guard_ns. The
  R16 formula T/2 - nonoverlap(50 %) - advance(50 %) is reported as win_f; it is ~3 ns too
  long because the delayed phase also turns ON adv after the early one (measured: window =
  T/2 - no - 2 adv within 0.07 ns).

Testbench (test_clockgen_nonoverlap / test_phi2_window): `clkgen` driven by an ideal mod_clk
at loop.fs_hz (clockgen.edge_ns edges). Each phase output is loaded with clockgen.load_ff
(ASSUMED). cmp_clk drives the real `cmp`. Grid: 5 MOS corners x -40/27/125 C x VDD
3.0/3.3/3.6 V. The minimums are checked at every point, the maximums at VDD 3.3 V only.

test_cmp_timing_contract / test_fb_lead: co-simulation with the codec_core clk/4 divider
model (behavioural PWL, from the src/codec_core.v header). clk = 24.576 MHz with rising
edges k = 0, 1, 2, ...; div = k mod 4, mod_clk = div[1]. mod_clk therefore rises on
k = 2 (mod 4) and falls on k = 0 (mod 4), which is also the mod_ce edge (div 3 -> 0)
where codec_core samples adc_bit_int and adc_fb changes; its output flop adds half a clk.
At the analog block mod_clk arrives clockgen.modclk_delay_ns after the clk edge (half clk
included) and adc_fb clockgen.fb_skew_ns from there (negative: before it). The chain is clkgen -> cmp (cmp_clk) -> q, plus
adc_fb -> dacsel (ph = p2d, the DAC switches' phase) -> sel outputs (load_ff each). The
comparator input alternates +-comparator.res_uv and changes mid-phi2, so q toggles every
cycle.
- setup: clk sampling edge - the last time q was outside the f VDD band of its sampled
  value >= clockgen.setup_ns_min. The sampled bit must be the expected one.
- hold: the first time after the edge that q leaves that band - edge >= clockgen.hold_ns_min.
- fb_lead: the strict START-ON of the phi2 switches (earliest of p2, p2b, p2d, p2db, which
  is conservative: the DAC switches are on p2d) - the time both dacsel internal fb nets
  (fbi, fbb) are settled within f VDD of their rails >= clockgen.fb_lead_ns_min. The off
  side's enables must also stay strictly off through phi2 (no select glitch).
"""
import functools
import os
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ANALOG = os.path.dirname(HERE)
sys.path[:0] = [HERE, ANALOG, os.path.join(ANALOG, "sim")]

import specs  # noqa: E402
from spice import CORNERS, run  # noqa: E402
import clockgen  # noqa: E402
import comparator  # noqa: E402
import switches  # noqa: E402

S = specs.load()
TEMPS = (-40, 27, 125)
VDDS = (3.0, 3.3, 3.6)
VDD_MAX = 3.3                       # the maximums are defined at 3.3 V (R16)
GRID = tuple((c, t, v) for c in CORNERS for t in TEMPS for v in VDDS)
JOBS = 4
T_MOD = 1 / S["loop.fs_hz"]
T_HALF = T_MOD / 2
T_CLK = T_MOD / 4                   # 24.576 MHz
T_EDGE = S["clockgen.edge_ns"] * 1e-9
F = S["clockgen.strict_frac"]
PHASES = ("p1", "p1d", "p2", "p2d", "p1b", "p1db", "p2b", "p2db")
LOAD = S["clockgen.load_ff"]


def _pmap(fn, pts):
    with ThreadPoolExecutor(max_workers=JOBS) as ex:
        return list(ex.map(fn, pts))


# ---------------------------------------------------------------- edge helpers
def _first(t, v, th, rising, t0):
    """First crossing of th in the given direction after t0 (inf if none)."""
    s = v > th
    k = np.nonzero((s[1:] & ~s[:-1]) if rising else (~s[1:] & s[:-1]))[0]
    k = k[t[k + 1] > t0]
    if len(k) == 0:
        return np.inf
    i = k[0]
    return float(t[i] + (th - v[i]) * (t[i + 1] - t[i]) / (v[i + 1] - v[i]))


def _off_strict(d, ph, t0, vdd):
    t = d["time"]
    return max(_first(t, d[f"v({ph})"], F * vdd, False, t0),
               _first(t, d[f"v({ph}b)"], (1 - F) * vdd, True, t0))


def _on_start(d, ph, t0, vdd):
    t = d["time"]
    return min(_first(t, d[f"v({ph})"], F * vdd, True, t0),
               _first(t, d[f"v({ph}b)"], (1 - F) * vdd, False, t0))


def _off_start(d, ph, t0, vdd):
    t = d["time"]
    return min(_first(t, d[f"v({ph})"], (1 - F) * vdd, False, t0),
               _first(t, d[f"v({ph}b)"], F * vdd, True, t0))


def _off50(d, ph, t0, vdd):
    t = d["time"]
    return max(_first(t, d[f"v({ph})"], vdd / 2, False, t0),
               _first(t, d[f"v({ph}b)"], vdd / 2, True, t0))


def _on50(d, ph, t0, vdd):
    t = d["time"]
    return min(_first(t, d[f"v({ph})"], vdd / 2, True, t0),
               _first(t, d[f"v({ph}b)"], vdd / 2, False, t0))


def phase_timing(d, vdd, t_fall, t_rise):
    """Nonoverlap / advance (strict and 50 %) and the phi2 / phi1 windows [ns] for the
    mod_clk fall at t_fall (phase 1 -> 2) and the mod_clk rise at t_rise (2 -> 1)."""
    r = {}
    for a, b, t0, tag in (("p1", "p2", t_fall, "12"), ("p2", "p1", t_rise, "21")):
        on_b = min(_on_start(d, b, t0, vdd), _on_start(d, b + "d", t0, vdd))
        on_b50 = min(_on50(d, b, t0, vdd), _on50(d, b + "d", t0, vdd))
        r[f"no{tag}"] = (on_b - _off_strict(d, a + "d", t0, vdd)) * 1e9
        r[f"no50_{tag}"] = (on_b50 - _off50(d, a + "d", t0, vdd)) * 1e9
        r[f"adv{tag}"] = (_off_start(d, a + "d", t0, vdd) - _off_strict(d, a, t0, vdd)) * 1e9
        r[f"adv50_{tag}"] = (_off50(d, a + "d", t0, vdd) - _off50(d, a, t0, vdd)) * 1e9
        # ruling R21: the charge-transfer window is measured directly. Charge moves only
        # while BOTH the early phase (op-amp-side switch) and its delayed phase (input-side
        # switch) conduct: from the later 50 % ON of the pair to the earlier 50 % OFF. The
        # old formula T/2 - no50 - adv50 is kept as win_f (it misses that the delayed
        # phase also turns ON adv after the early one). Phase 2's window is taken from the
        # previous mod_clk fall (t0 - T_MOD for tag "12"), so it ends inside the record.
        ts = t0 - T_MOD if tag == "12" else t0
        start = max(_on50(d, b, ts, vdd), _on50(d, b + "d", ts, vdd))
        end = min(_off50(d, b, start, vdd), _off50(d, b + "d", start, vdd))
        r[f"win{tag}"] = (end - start) * 1e9
        r[f"win_f{tag}"] = T_HALF * 1e9 - r[f"no50_{tag}"] - r[f"adv50_{tag}"]
    r["no_min"] = min(r["no12"], r["no21"])
    r["adv_min"] = min(r["adv12"], r["adv21"])
    r["no50_max"] = max(r["no50_12"], r["no50_21"])
    r["adv50_max"] = max(r["adv50_12"], r["adv50_21"])
    r["win_min"] = min(r["win12"], r["win21"])
    r["win_f_min"] = min(r["win_f12"], r["win_f21"])
    return r


# ---------------------------------------------------------------- phase testbench
T0 = 20e-9


def _tb_phases():
    L = [clockgen.INCLUDE, clockgen.netlist(), comparator.netlist(),
         "Vdd vdd 0 {vdd}", "Vdc vddc 0 {vdd}",
         f"Vm mod_clk 0 pulse(0 {{vdd}} {T0} {T_EDGE} {T_EDGE} {T_HALF - T_EDGE} {T_MOD})",
         "Xg vddc 0 mod_clk " + " ".join(PHASES) + " cmp_clk clkgen",
         *[f"C{p} {p} 0 {LOAD}f" for p in PHASES],
         "Xc vdd 0 inp inn cmp_clk q qb cmp", "Vp inp 0 {vdd/2+50u}", "Vn inn 0 {vdd/2-50u}",
         f"Cq q 0 {S['comparator.load_ff']}f", f"Cqb qb 0 {S['comparator.load_ff']}f",
         f".tran 10p {T0 + 3 * T_MOD}",
         ".save " + " ".join(f"v({p})" for p in PHASES) + " v(mod_clk) i(vdc)"]
    return "\n".join(L) + "\n"


def phases_point(corner, temp, vdd):
    d = run(_tb_phases(), corner=corner, temp=temp, vdd=vdd)
    t_rise = T0 + 2 * T_MOD + T_EDGE / 2                 # the third period
    t_fall = t_rise + T_HALF
    r = phase_timing(d, vdd, t_fall, t_rise)
    t = d["time"]
    m = (t >= T0 + T_MOD) & (t <= T0 + 3 * T_MOD)
    r["p_uw"] = float(-np.trapezoid(d["i(vdc)"][m], t[m]) / (t[m][-1] - t[m][0]) * vdd * 1e6)
    return r


@functools.cache
def phases_grid():
    return dict(zip(GRID, _pmap(lambda p: phases_point(*p), GRID)))


# ---------------------------------------------------------------- co-simulation
N_CYC = 6


def divider_model(n_cyc=N_CYC, t0=T0):
    """codec_core clk/4: clk rising edges t0 + k T_CLK. Returns the mod_clk edge list
    [(t, level)] at the analog block, the sampling (mod_ce) edges, and the adc_fb change
    times (n-th entry: the edge after decision n)."""
    dly = S["clockgen.modclk_delay_ns"] * 1e-9
    mod, samp = [], []
    for k in range(1, 4 * (n_cyc + 1) + 1):
        tk = t0 + k * T_CLK
        if k % 4 == 2:
            mod.append((tk + dly, 1))
        elif k % 4 == 0:
            mod.append((tk + dly, 0))
            samp.append(tk)
    fb = [ts + dly + S["clockgen.fb_skew_ns"] * 1e-9 for ts in samp]
    return mod, samp, fb


def _pwl(edges, v0, hi):
    pts = [(0.0, v0)]
    for t, lv in edges:
        prev = pts[-1][1]
        pts += [(t - T_EDGE / 2, prev), (t + T_EDGE / 2, hi * lv)]
    return " ".join(f"{t:.6e} {v:.6g}" for t, v in pts)


def _tb_cosim(vdd):
    mod, samp, fbt = divider_model()
    res = S["comparator.res_uv"] * 1e-6
    vin = [res if n % 2 == 0 else -res for n in range(N_CYC)]
    bits = [int(v > 0) for v in vin]
    # comparator input n is applied mid-phi2 before the phi1 of decision n
    vin_edges = [(samp[n - 1] + T_HALF / 2, vin[n]) for n in range(1, N_CYC)]
    vpts = [(0.0, vin[0])]
    for t, v in vin_edges:
        vpts += [(t, vpts[-1][1]), (t + T_EDGE, v)]
    fb_edges = [(fbt[n], bits[n]) for n in range(N_CYC)]
    L = [clockgen.INCLUDE, clockgen.netlist(), comparator.netlist(), switches.netlist(),
         "Vdd vdd 0 {vdd}",
         f"Vm mod_clk 0 pwl({_pwl(mod, 0, vdd)})",
         f"Vfb fb 0 pwl({_pwl(fb_edges, 0, vdd)})",
         "Vvd vd 0 pwl(" + " ".join(f"{t:.6e} {v:.9e}" for t, v in vpts) + ")",
         "Bp inp 0 v={vdd/2}+0.5*v(vd)", "Bn inn 0 v={vdd/2}-0.5*v(vd)",
         "Xg vdd 0 mod_clk " + " ".join(PHASES) + " cmp_clk clkgen",
         *[f"C{p} {p} 0 {LOAD}f" for p in PHASES],
         "Xc vdd 0 inp inn cmp_clk q qb cmp",
         f"Cq q 0 {S['comparator.load_ff']}f", f"Cqb qb 0 {S['comparator.load_ff']}f",
         "Xd fb p2d sp spb sn snb vdd 0 dacsel",
         *[f"C{p} {p} 0 {LOAD}f" for p in ("sp", "spb", "sn", "snb")],
         ".options reltol=1e-5",
         f".tran 10p {samp[-1] + 10e-9}",
         ".save v(q) v(sp) v(spb) v(sn) v(snb) v(xd.fbi) v(xd.fbb) "
         + " ".join(f"v({p})" for p in PHASES)]
    return "\n".join(L) + "\n", samp, fbt, bits


def _settled_after(t, v, target, band, t0, t1):
    """Last time in [t0, t1] that |v - target| > band (t0 if never)."""
    m = (t >= t0) & (t <= t1)
    bad = np.nonzero(m & (np.abs(v - target) > band))[0]
    return float(t[bad[-1] + 1]) if len(bad) else t0


def cosim_point(corner, temp, vdd):
    deck, samp, fbt, bits = _tb_cosim(vdd)
    d = run(deck, corner=corner, temp=temp, vdd=vdd)
    t, q = d["time"], d["v(q)"]
    band = F * vdd
    out = dict(setup=[], hold=[], fb_lead=[], ok=True, glitch=0.0)
    for n in range(1, N_CYC):          # decision 0 follows the clkgen start-up
        ts, target = samp[n], vdd * bits[n]
        if abs(np.interp(ts, t, q) - target) > band:
            out["ok"] = False
        bad = np.abs(q - target) > band
        before = np.nonzero(bad & (t < ts))[0]
        after = np.nonzero(bad & (t > ts))[0]
        out["setup"].append((ts - t[before[-1] + 1]) * 1e9 if len(before) else np.inf)
        out["hold"].append((t[after[0]] - ts) * 1e9 if len(after) else np.inf)
        # fb_lead: fb nets settled vs the first phi2 switch starting to close
        b = bits[n]
        t_fb = max(_settled_after(t, d["v(xd.fbi)"], vdd * b, band, fbt[n] - 1e-9,
                                  ts + T_HALF),
                   _settled_after(t, d["v(xd.fbb)"], vdd * (1 - b), band, fbt[n] - 1e-9,
                                  ts + T_HALF))
        t_close = min(_on_start(d, ph, ts, vdd) for ph in ("p2", "p2d"))
        out["fb_lead"].append((t_close - t_fb) * 1e9)
        # the off side's enables through phi2: (sn, snb) if b == 1 else (sp, spb)
        off, offb = ("sn", "snb") if b else ("sp", "spb")
        tf = ts + S["clockgen.modclk_delay_ns"] * 1e-9      # mod_clk falls: phi2 begins
        w = (t > ts) & (t < tf + T_HALF)
        out["glitch"] = max(out["glitch"], float(d[f"v({off})"][w].max()),
                            float(vdd - d[f"v({offb})"][w].min()))
    out["glitch_ok"] = out["glitch"] < band
    for k in ("setup", "hold", "fb_lead"):
        out[f"{k}_min"] = float(min(out[k]))
    return out


@functools.cache
def cosim_grid():
    return dict(zip(GRID, _pmap(lambda p: cosim_point(*p), GRID)))


# ---------------------------------------------------------------- tests
def test_ports_stdcells_and_area():
    txt = clockgen.netlist()
    assert txt.splitlines()[0].split() == [".subckt", "clkgen", *clockgen.PORTS]
    assert clockgen.PORTS == ("vdd", "vss", "mod_clk", "p1", "p1d", "p2", "p2d", "p1b",
                              "p1db", "p2b", "p2db", "cmp_clk")
    body = [ln for ln in txt.splitlines()[1:-1] if ln.strip() and not ln.startswith("*")]
    assert body and all(ln.split()[-1].startswith("gf180mcu_fd_sc_mcu7t5v0__")
                        for ln in body), body
    assert os.path.exists(clockgen.STD_CELL_SPICE)
    assert clockgen.area_um2() <= S["clockgen.area_um2_max"]


@pytest.mark.slow
def test_clockgen_nonoverlap():
    """Minimums (strict) at every corner x temp x VDD; maximums (50 %) at VDD 3.3 V."""
    g = phases_grid()
    bad = {p: (r["no_min"], r["adv_min"]) for p, r in g.items()
           if r["no_min"] < S["clockgen.nonoverlap_ns_min"]
           or r["adv_min"] < S["clockgen.advance_ns_min"]}
    assert not bad, bad
    bad = {p: (r["no50_max"], r["adv50_max"]) for p, r in g.items() if p[2] == VDD_MAX
           and (r["no50_max"] > S["clockgen.nonoverlap_ns_max"]
                or r["adv50_max"] > S["clockgen.advance_ns_max"])}
    assert not bad, bad


@pytest.mark.slow
def test_phi2_window():
    """R21 binding check: the measured charge-transfer window >= clockgen.window_ns_min and
    >= ota1.settle_half_bias_ns_max + clockgen.window_guard_ns
    at every corner x temp x VDD, for both phases."""
    bad = {p: r["win_min"] for p, r in phases_grid().items()
           if r["win_min"] < max(S["clockgen.window_ns_min"],
                                 S["ota1.settle_half_bias_ns_max"] + S["clockgen.window_guard_ns"])}
    assert not bad, bad


@pytest.mark.slow
def test_cmp_timing_contract():
    bad = {p: (r["ok"], r["setup_min"], r["hold_min"]) for p, r in cosim_grid().items()
           if not r["ok"] or r["setup_min"] < S["clockgen.setup_ns_min"]
           or r["hold_min"] < S["clockgen.hold_ns_min"]}
    assert not bad, bad


@pytest.mark.slow
def test_fb_lead():
    bad = {p: (r["fb_lead_min"], r["glitch"]) for p, r in cosim_grid().items()
           if r["fb_lead_min"] < S["clockgen.fb_lead_ns_min"] or not r["glitch_ok"]}
    assert not bad, bad


# ---------------------------------------------------------------- results
def _worst(g, key, fn=min, filt=lambda p: True):
    pts = [p for p in g if filt(p)]
    w = fn(pts, key=lambda p: g[p][key])
    return g[w][key], w


def write_results(path=os.path.join(ANALOG, "results", "clockgen.txt")):
    g, c = phases_grid(), cosim_grid()
    L = ["# clockgen (analog/blocks/clockgen.py), Plan 2 Task 7. Generated by "
         "analog/blocks/test_clockgen.py",
         f"# cells: {clockgen.cell_counts()}",
         f"# area estimate {clockgen.area_um2():.0f} um^2 (LEF cell area / "
         f"{clockgen.UTILIZATION} utilization; clockgen.area_um2_max "
         f"{S['clockgen.area_um2_max']:.0f})",
         f"# load {LOAD:.0f} fF per phase output (ASSUMED), cmp_clk -> real cmp; "
         f"strict = {F:.0%}/{1 - F:.0%} VDD (ruling R16)",
         f"# limits: nonoverlap strict >= {S['clockgen.nonoverlap_ns_min']}, 50 % (3.3 V) <= "
         f"{S['clockgen.nonoverlap_ns_max']}; advance strict >= {S['clockgen.advance_ns_min']},"
         f" 50 % (3.3 V) <= {S['clockgen.advance_ns_max']}; charge-transfer window (R21) >= "
         f"{S['clockgen.window_ns_min']} and >= ota1.settle_half_bias_ns_max "
         f"{S['ota1.settle_half_bias_ns_max']} + {S['clockgen.window_guard_ns']}; setup >= {S['clockgen.setup_ns_min']}, hold >= "
         f"{S['clockgen.hold_ns_min']}, fb_lead >= {S['clockgen.fb_lead_ns_min']} ns",
         "# win_min: both phases of the pair conducting (R21); win_R16: the old T/2 - no50 -"
         " adv50 formula, for comparison",
         f"# co-sim: mod_clk at clk + {S['clockgen.modclk_delay_ns']} ns, adc_fb + "
         f"{S['clockgen.fb_skew_ns']} ns more (ASSUMED)",
         "# corner   T[C]  VDD  no_strict  no50_max  adv_strict  adv50_max  win_min  win_R16  "
         "setup  hold  fb_lead  sel_glitch[V]  P_clkgen[uW]"]
    for p in GRID:
        r, k = g[p], c[p]
        L.append(f"{p[0]:<8} {p[1]:>5}  {p[2]:.1f}  {r['no_min']:9.2f}  {r['no50_max']:8.2f}  "
                 f"{r['adv_min']:10.2f}  {r['adv50_max']:9.2f}  {r['win_min']:7.2f}  "
                 f"{r['win_f_min']:7.2f}  {k['setup_min']:5.1f}  {k['hold_min']:4.1f}  {k['fb_lead_min']:7.2f}  "
                 f"{k['glitch']:13.3f}  {r['p_uw']:12.0f}")
    for key, fn, lab, filt in (("no_min", min, "nonoverlap strict min", lambda p: True),
                               ("adv_min", min, "advance strict min", lambda p: True),
                               ("no50_max", max, "nonoverlap 50 % max (3.3 V)",
                                lambda p: p[2] == VDD_MAX),
                               ("adv50_max", max, "advance 50 % max (3.3 V)",
                                lambda p: p[2] == VDD_MAX),
                               ("win_min", min, "charge-transfer window min (R21)", lambda p: True)):
        v, w = _worst(g, key, fn, filt)
        L.append(f"# worst {lab}: {v:.2f} ns at {w[0]} {w[1]} C {w[2]} V")
    for key, lab in (("setup_min", "setup"), ("hold_min", "hold"), ("fb_lead_min", "fb_lead")):
        v, w = _worst(c, key)
        L.append(f"# worst {lab}: {v:.2f} ns at {w[0]} {w[1]} C {w[2]} V")
    open(path, "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    write_results()
