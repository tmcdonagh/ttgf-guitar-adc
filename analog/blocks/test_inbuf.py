# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""Guitar input buffer + ui[5] bypass mux tests (Plan 2 Task 9). Limits: analog/specs.yaml
inbuf.*, switches.*, loop.*.

    .venv/bin/pytest analog/blocks/test_inbuf.py -q
    .venv/bin/python analog/blocks/test_inbuf.py      -> analog/results/inbuf.txt

Every testbench feeds `inbuf` from the real bias block (bias.netlist(), ibn_inbuf into
`ibias`; resistor corner per spice.RES_CORNER, so ss runs at res_ss: the low-current end of
the bias spread). VCM is an ideal {vdd}/2 source here (the buffer uses it only as a gate:
the leakage test checks that no current flows). Grid: 5 MOS corners x -40/27/125 C.

- test_inbuf_headroom: +-inbuf.guitar_vpk (1.2 V) and half of it, 1 kHz, at ua[0], VDD 3.0 V
  (where inbuf.input_vcm_min_v / max_v, VCM +- 1.2 V = 0.3-2.7 V, are defined), load
  inbuf.cl_ff. THD (harmonics 2-9 of one period after a 50 us lead from the DC operating
  point, FFT of 4096 uniform points; reltol 1e-6) <= inbuf.thd_db_max at the full peak and <= inbuf.thd_half_db_max at half
  (ruling R5). The gain (fundamental out / in) within inbuf.gain_tol_db of inbuf.gain.
- test_inbuf_settles_cs_kick: the int1 sampling network after the buffer: inmux (sel = 0)
  -> p1d TG -> Cs1 (loop.cs_ff) -> p1 TG -> VCM, the Cs top plate pre-charged in p2d to
  VCM + u/2 (what the p2d top-plate short leaves, decision (a)), routing inbuf.cl_ff -
  loop.cs_ff at the buffer output, ideal phases at the R16 maxima (loop_tb). DC input VCM
  +- 1.2 V at VDD 3.0 V: the Cs top plate settles to inbuf.settle_pct of the kick (~u/2)
  around its value at the end of the window (p1 starts to open) within inbuf.settle_ns_max
  of p1d turning on, and that sampled value is within inbuf.settle_pct of the kick + the
  buffer's static offset at that input (dc_offset) of the input.
- test_inbuf_noise: input-referred, loop.band_lo_hz..band_hi_hz, <= inbuf.noise_uvrms_max.
- test_inbuf_input_leakage: ua[0] biased from VCM through 1 Mohm, 125 C, en = 1 and 0:
  |gate current| <= inbuf.leak_na_max. (The TT pad ESD is not in the models.)
- test_bypass_mux_ron: each inmux TG, 10 mV across it, common level swept over
  switches.vmin_v..vmax_v at VDD 3.0 V: Ron x loop.cs_ff <= switches.rc_ns_max (the mux sees
  only Cs1p, the same RC budget as the loop TGs).
- test_inbuf_gain_step: FR-13 deferred (ruling R26): gain_sel is tied low and inert (gain at
  gain_sel = 1 equals gain at 0 within inbuf.gain_sel_inert_db_max).
- test_inbuf_handover_offset (R27): +-inbuf.handover_sigma x sigma (Pelgrom, inbuf.avt_*)
  between the native and PMOS pairs, as a series source on the PMOS pair's `in` gate; THD at
  +-1.2 V <= inbuf.thd_handover_db_max at typical / ss / ff, 27 C, VDD 3.0 V.
- test_loop_inbuf_front: one Task 8 loop run (typical 27 C, loop.rec_short_samples, kT/C on,
  reltol 1e-4) with inbuf + inmux driving vinp, against the cached direct run of the same
  record: |delta SNDR| <= inbuf.loop_delta_db_max + 2 loop.cm_sigma_diff_db (ruling R25 form) and the integrator
  swing co-metric (test_loop.pair_agrees).
"""
import functools
import math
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
import bias  # noqa: E402
import inbuf  # noqa: E402
import switches  # noqa: E402

S = specs.load()
TEMPS = (-40, 27, 125)
GRID = tuple((c, t) for c in CORNERS for t in TEMPS)
JOBS = 1                         # the loop campaign holds the other simulation slot
VDD_RANGE = 3.0                  # inbuf.input_vcm_min_v / max_v are defined at VDD 3.0 V
VDD_NOM = 3.3
BIAS_OUTS = ("ibn_ota1", "ibn_ota2", "ibn_inbuf", "ibn_probebuf")
F0 = 1e3
N_FFT = 4096
LEAD = 0.05                      # THD: start-up lead before the analysed period [periods]
R_BIAS = 1e6                     # external 1 Mohm bias on ua[0]
DV = 0.01


def _pmap(fn, pts):
    with ThreadPoolExecutor(max_workers=JOBS) as ex:
        return list(ex.map(fn, pts))


def _head(en="{vdd}"):
    nodes = ["ib" if o == "ibn_inbuf" else f"bo_{o}" for o in BIAS_OUTS]
    return [inbuf.netlist(), bias.netlist(), "Xb vdd 0 " + " ".join(nodes) + " bias",
            *[f"Vbo_{o} bo_{o} 0 0.6" for o in BIAS_OUTS if o != "ibn_inbuf"],
            "Vdd vdd 0 {vdd}", "Vcm vcm 0 {vdd/2}", f"Ven en 0 {en}", "Vgs gsel 0 0"]


# ---------------------------------------------------------------- THD
def thd_point(corner, temp, amp, vdd=VDD_RANGE, f0=F0):
    """THD [dB] (harmonics 2-9) and gain [dB] of the buffer at amp V peak, f0."""
    t0 = 1 / f0
    L = _head() + [f"Vin in 0 dc {{vdd/2}} sin({{vdd/2}} {amp} {f0})",
                   "Xi vdd 0 in out vcm en gsel ib inbuf", f"Cl out 0 {S['inbuf.cl_ff']}f",
                   ".options reltol=1e-6 abstol=1e-14 vntol=1e-9",
                   f".tran 20n {(1 + LEAD) * t0} {LEAD * t0} 20n", ".save v(in) v(out)"]
    d = run("\n".join(L) + "\n", corner=corner, temp=temp, vdd=vdd, timeout=1800)
    tt = LEAD * t0 + np.arange(N_FFT) * t0 / N_FFT
    y = np.fft.rfft(np.interp(tt, d["time"], d["v(out)"])) / N_FFT * 2
    x = np.fft.rfft(np.interp(tt, d["time"], d["v(in)"])) / N_FFT * 2
    h = np.abs(y[2:10])
    return dict(thd_db=float(20 * np.log10(np.sqrt(np.sum(h ** 2)) / abs(y[1]))),
                gain_db=float(20 * np.log10(abs(y[1]) / abs(x[1]))),
                h_db=[float(20 * np.log10(v / abs(y[1]) + 1e-30)) for v in h])


@functools.cache
def thd_grid(frac):
    amp = S["inbuf.guitar_vpk"] * frac
    return dict(zip(GRID, _pmap(lambda p: thd_point(*p, amp), GRID)))


# ---------------------------------------------------------------- Cs kick settling
def settle_point(corner, temp, u, vdd=VDD_RANGE, n_per=4):
    """Cs1 sampling-network kick at DC input VCM + u (module docstring). Returns the settling
    time [ns] from p1d on, the window [ns] (p1d on -> p1 off), the kick [V] and the error of
    the sampled top plate at p1 off vs the input [V] (buffer offset + settling)."""
    import loop_tb as LT
    ph = LT.ideal_phase_times()
    L = _head() + [switches.netlist(), f"Vin in 0 {{vdd/2+{u}}}",
                   "Xi vdd 0 in out vcm en gsel ib inbuf",
                   f"Cr out 0 {S['inbuf.cl_ff'] - S['loop.cs_ff']}f",
                   "Xm vdd 0 out ext 0 vinp inmux", "Vext ext 0 {vdd/2}",
                   "Bpre pre 0 v=v(vcm)+0.5*(v(in)-v(vcm))",
                   "Xs1 vinp a p1d p1db vdd 0 tg", "Xs2 pre a p2d p2db vdd 0 tg",
                   f"Cs a b {S['loop.cs_ff']}f",
                   "Xs3 b vcm p1 p1b vdd 0 tg", "Xs4 b vcm p2 p2b vdd 0 tg"]
    for k, (a, b) in ph.items():
        L += [f"V{k} {k} 0 {LT._pulse(a, b, vdd)}", f"V{k}b {k}b 0 {LT._pulse(a, b, vdd, inv=True)}"]
    L += [".options reltol=1e-5", f".tran 0.02n {n_per * LT.T}", ".save v(out) v(a) v(in)"]
    d = run("\n".join(L) + "\n", corner=corner, temp=temp, vdd=vdd)
    t, va, vo = d["time"], d["v(a)"], d["v(out)"]
    k = n_per - 2
    # window: p1d 50 % on -> the START of the p1 falling edge (the p1 TG's own charge
    # injection during its edge is not settling)
    t_on, t_off = ph["p1d"][0] + k * LT.T, ph["p1"][1] + k * LT.T - LT.T_EDGE / 2
    # final value: the sampled top plate at the end of the window (the unloaded output before
    # p1d is not a valid reference: at ff -40 C it is still recovering from the previous
    # p1d / p2 edges, -14 mV at VCM - 1 V). kick = the step the top plate sees at p1d.
    final = float(np.interp(t_off, t, va))
    kick = abs(final - float(np.interp(t_on - 1e-9, t, va)))
    tol = S["inbuf.settle_pct"] / 100 * kick
    w = np.nonzero((t >= t_on) & (t <= t_off))[0]
    bad = w[np.abs(va[w] - final) > tol]
    ts = float(t[bad[-1] + 1] - t_on) if len(bad) else 0.0
    vin = float(np.interp(t_off, t, d["v(in)"]))
    return dict(ts_ns=ts * 1e9, win_ns=(t_off - t_on) * 1e9, kick=kick,
                err_end=final - vin)


def dc_offset(corner, temp, u, vdd=VDD_RANGE):
    """Static out - in [V] of the buffer at input VCM + u (DC operating point, no Cs)."""
    L = _head() + [f"Vin in 0 {{vdd/2+{u}}}", "Xi vdd 0 in out vcm en gsel ib inbuf", ".op",
                   ".save v(out) v(in)"]
    d = run("\n".join(L) + "\n", corner=corner, temp=temp, vdd=vdd)
    return float(d["v(out)"][0] - d["v(in)"][0])


@functools.cache
def settle_grid():
    u = S["inbuf.guitar_vpk"]
    pts = [(c, t, s * u) for c, t in GRID for s in (1, -1)]
    return dict(zip(pts, _pmap(lambda p: settle_point(*p), pts)))


# ---------------------------------------------------------------- noise
def noise_point(corner, temp, vdd=VDD_NOM):
    lo, hi = S["loop.band_lo_hz"], S["loop.band_hi_hz"]
    L = _head() + ["Vin in 0 dc {vdd/2} ac 1", "Xi vdd 0 in out vcm en gsel ib inbuf",
                   f"Cl out 0 {S['inbuf.cl_ff']}f", f".noise v(out) Vin dec 50 {lo} {hi}"]
    d = run("\n".join(L) + "\n", corner=corner, temp=temp, vdd=vdd)
    f, vn = d["frequency"].real, d["inoise_spectrum"].real
    return dict(vrms=float(np.sqrt(np.trapezoid(vn ** 2, f))), f=f, vn=vn)


@functools.cache
def noise_grid():
    return dict(zip(GRID, _pmap(lambda p: noise_point(*p), GRID)))


# ---------------------------------------------------------------- leakage, supply
def op_point(corner, temp, en=True, vdd=VDD_NOM):
    """Gate current of ua[0] [A] (1 Mohm to VCM) and the buffer's own supply current [A] (its
    vdd pin on a separate source; it includes the bias current its diode passes into the
    bias block's ibn_inbuf sink)."""
    L = _head("{vdd}" if en else "0") + [
        f"Rb vcm inp {R_BIAS:g}", "Vsn inp in 0", "Vsi ib ibi 0",
        "Xi vddi 0 in out vcm en gsel ibi inbuf", "Vddi vddi 0 {vdd}",
        f"Cl out 0 {S['inbuf.cl_ff']}f", ".op", ".save i(vsn) i(vddi) v(out) v(in)"]
    d = run("\n".join(L) + "\n", corner=corner, temp=temp, vdd=vdd)
    return dict(i_gate=float(d["i(vsn)"][0]), i_dd=float(-d["i(vddi)"][0]),
                v_out=float(d["v(out)"][0]), v_in=float(d["v(in)"][0]))


# ---------------------------------------------------------------- stability, input filter
def peaking_db(corner, temp, u, vdd=VDD_NOM):
    """Highest gain [dB] of the buffer over 1 MHz-1 GHz at input VCM + u, into inbuf.cl_ff."""
    L = _head() + [f"Vin in 0 dc {{vdd/2+{u}}} ac 1", "Xi vdd 0 in out vcm en gsel ib inbuf",
                   f"Cl out 0 {S['inbuf.cl_ff']}f", ".ac dec 40 1meg 1g", ".save v(out)"]
    d = run("\n".join(L) + "\n", corner=corner, temp=temp, vdd=vdd)
    return float(20 * np.log10(np.abs(d["v(out)"]).max()))


@functools.cache
def peaking_grid():
    u = S["inbuf.guitar_vpk"]
    pts = [(c, t, k * u) for c, t in GRID for k in (-1, 0, 1)]
    return dict(zip(pts, _pmap(lambda p: peaking_db(*p), pts)))


def filter_point(corner, temp, u, vdd=VDD_NOM):
    """(resistance [ohm], capacitance [F]) of infilt at input VCM + u, from its AC response."""
    f = 1e6
    L = [inbuf.filter_netlist(), f"Vi in 0 dc {{vdd/2+{u}}} ac 1", "Xf 0 in out infilt",
         f".ac lin 1 {f:g} {f:g}", ".save i(vi) v(out)"]
    d = run("\n".join(L) + "\n", corner=corner, temp=temp, vdd=vdd)
    i, v = -d["i(vi)"][0], d["v(out)"][0]
    return float(((1 - v) / i).real), float((i / v).imag / (2 * np.pi * f))


# ---------------------------------------------------------------- mux
def mux_ron(corner, temp, path, vdd=VDD_RANGE):
    """Ron [ohm] of the selected inmux TG vs common level (path "buf": sel 0, "ext": sel 1)."""
    lo, hi = S["switches.vmin_v"], S["switches.vmax_v"]
    sel = "0" if path == "buf" else "{vdd}"
    buf, ext = ("a", "nx") if path == "buf" else ("nx", "a")   # nx: the deselected input
    L = [inbuf.mux_netlist(), "Vdd vdd 0 {vdd}", f"Vsel sel 0 {sel}", "Va a 0 1.5",
         f"Vb b a {DV}", "Vm b o 0", "Rnx nx 0 1e12", f"Xm vdd 0 {buf} {ext} sel o inmux",
         f".dc Va {lo} {hi} 0.01", ".save i(vm) v(a)"]
    d = run("\n".join(L) + "\n", corner=corner, temp=temp, vdd=vdd)
    return d["v(a)"], DV / np.abs(d["i(vm)"])


@functools.cache
def mux_grid():
    pts = [(c, t, path) for c, t in GRID for path in ("buf", "ext")]

    def one(p):
        v, r = mux_ron(*p)
        k = int(np.argmax(r))
        return dict(ron_max=float(r[k]), v_at=float(v[k]))
    return dict(zip(pts, _pmap(one, pts)))


# ---------------------------------------------------------------- tests (fast)
def test_ports_and_area():
    txt = inbuf.netlist()
    assert ".subckt inbuf " + " ".join(inbuf.PORTS) in txt
    assert inbuf.PORTS == ("vdd", "vss", "in", "out", "vcm", "en", "gain_sel", "ibias")
    assert ".subckt inmux " + " ".join(inbuf.MUX_PORTS) in txt
    assert inbuf.area_um2() <= S["inbuf.area_um2_max"]
    # ua[0] sees only native gates (XN2) and the PMOS-pair gate (XP2): no drain / source
    pins = [ln.split()[1:5] for ln in txt.split(".subckt inmux")[0].splitlines()
            if ln.startswith("X")]
    assert all("in" not in (d, s, b) for d, g, s, b in pins)
    # VCM is not connected to any device (no DC / LF current from the 50 kohm VCM node)
    assert not any("vcm" in ln.split()[1:5] for ln in txt.splitlines() if ln.startswith("X"))


def test_inbuf_input_leakage():
    """ua[0] at 125 C, every corner, buffer on and off: |gate current| <= inbuf.leak_na_max."""
    lim = S["inbuf.leak_na_max"] * 1e-9
    bad = {}
    for c in CORNERS:
        for en in (True, False):
            r = op_point(c, 125, en)
            if abs(r["i_gate"]) > lim:
                bad[(c, en)] = r["i_gate"]
    assert not bad, bad


def gain_db_point(corner, temp, gsel, vdd=VDD_NOM, f=F0):
    """Small-signal gain [dB] out / in at f, with gain_sel at 0 or VDD."""
    L = _head() + ["Vin in 0 dc {vdd/2} ac 1", "Xi vdd 0 in out vcm en gsx ib inbuf",
                   f"Vgx gsx 0 {'{vdd}' if gsel else 0}", f"Cl out 0 {S['inbuf.cl_ff']}f",
                   f".ac lin 1 {f} {f}", ".save v(out) v(in)"]
    d = run("\n".join(L) + "\n", corner=corner, temp=temp, vdd=vdd)
    return float(20 * np.log10(abs(d["v(out)"][0] / d["v(in)"][0])))


def test_inbuf_gain_step():
    """FR-13 is deferred (ruling R26): gain_sel is tied low and must be inert. The gain at
    gain_sel = 1 equals the gain at gain_sel = 0 within inbuf.gain_sel_inert_db_max (typical
    27 C), and both are inbuf.gain within inbuf.gain_tol_db."""
    g0, g1 = gain_db_point("typical", 27, 0), gain_db_point("typical", 27, 1)
    assert abs(g1 - g0) <= S["inbuf.gain_sel_inert_db_max"], (g0, g1)
    assert abs(g0 - 20 * math.log10(S["inbuf.gain"])) <= S["inbuf.gain_tol_db"], g0


def handover_sigma_v():
    """R27: sigma [V] of the offset between the native and the PMOS pair: RSS of each pair's
    Pelgrom dVT sigma A_VT / sqrt(W L m) (drawn area of one device of the pair)."""
    d = inbuf.DEFAULTS
    s_n = S["inbuf.avt_nat_mv_um"] / math.sqrt(d["w_nat"] * d["l_nat"] * d["m_nat"])
    s_p = S["inbuf.avt_p_mv_um"] / math.sqrt(d["w_pp"] * d["l_pp"] * d["m_pp"])
    return math.hypot(s_n, s_p) * 1e-3


@functools.cache
def handover_grid():
    """THD at +-inbuf.guitar_vpk, VDD_RANGE, with +-handover_sigma x sigma in series with the
    PMOS pair's `in` gate (inbuf p_gate_os_v), typical / ss / ff at 27 C."""
    vos = S["inbuf.handover_sigma"] * handover_sigma_v()
    pts = [(c, 27, sgn * vos) for c in ("typical", "ss", "ff") for sgn in (1, -1)]
    orig = inbuf.netlist

    def one(p):
        inbuf.netlist = lambda **q: orig(**{"p_gate_os_v": p[2], **q})
        try:
            return thd_point(p[0], p[1], S["inbuf.guitar_vpk"])
        finally:
            inbuf.netlist = orig
    return dict(zip(pts, [one(p) for p in pts]))


# ---------------------------------------------------------------- tests (slow)
@pytest.mark.slow
def test_inbuf_headroom():
    g = S["inbuf.gain"]
    bad = {}
    for frac, key in ((1.0, "inbuf.thd_db_max"), (0.5, "inbuf.thd_half_db_max")):
        for p, r in thd_grid(frac).items():
            if r["thd_db"] > S[key]:
                bad[(frac,) + p] = ("thd", r["thd_db"])
            if abs(r["gain_db"] - 20 * math.log10(g)) > S["inbuf.gain_tol_db"]:
                bad[(frac,) + p] = ("gain", r["gain_db"])
    assert not bad, bad


@pytest.mark.slow
def test_inbuf_settles_cs_kick():
    lim = S["inbuf.settle_ns_max"]
    bad = {p: r["ts_ns"] for p, r in settle_grid().items() if r["ts_ns"] > lim}
    assert not bad, bad
    for p, r in settle_grid().items():
        tol = S["inbuf.settle_pct"] / 100 * r["kick"] + abs(dc_offset(*p))
        assert abs(r["err_end"]) <= tol, (p, r["err_end"], tol)


@pytest.mark.slow
def test_inbuf_handover_offset():
    """R27: a +-3 sigma offset between the native and PMOS pairs (the N/P hand-over step on
    the bottom of +-1.2 V peaks) stays within the accepted inbuf.thd_handover_db_max."""
    bad = {p: r["thd_db"] for p, r in handover_grid().items()
           if r["thd_db"] > S["inbuf.thd_handover_db_max"]}
    assert not bad, (handover_sigma_v(), bad)


@pytest.mark.slow
def test_inbuf_does_not_ring():
    """A supply kick from the digital core must die out before the sampling instant."""
    lim = S["inbuf.peaking_db_max"]
    bad = {p: v for p, v in peaking_grid().items() if v > lim}
    assert not bad, bad


@pytest.mark.slow
def test_input_filter():
    """infilt keeps its time constant and adds little noise over corners and input level."""
    lo, hi = S["inbuf.flt_tau_ns_min"], S["inbuf.flt_r_ohm_max"]
    u = S["inbuf.guitar_vpk"]
    pts = [(c, t, k * u) for c, t in GRID for k in (-1, 0, 1)]
    g = dict(zip(pts, _pmap(lambda p: filter_point(*p), pts)))
    print("R", min(r for r, _ in g.values()), max(r for r, _ in g.values()),
          "tau ns", min(r * c for r, c in g.values()) * 1e9, max(r * c for r, c in g.values()) * 1e9)
    bad = {p: (r, c) for p, (r, c) in g.items() if r * c * 1e9 < lo or r > hi}
    assert not bad, bad


@pytest.mark.slow
def test_inbuf_noise():
    lim = S["inbuf.noise_uvrms_max"] * 1e-6
    bad = {p: r["vrms"] * 1e6 for p, r in noise_grid().items() if r["vrms"] > lim}
    assert not bad, bad


@pytest.mark.slow
def test_bypass_mux_ron():
    lim = S["switches.rc_ns_max"] * 1e-9 / (S["loop.cs_ff"] * 1e-15)
    bad = {p: r for p, r in mux_grid().items() if r["ron_max"] > lim}
    assert not bad, (lim, bad)


# ---------------------------------------------------------------- loop with inbuf in front
@functools.cache
def loop_pair():
    """(inbuf-in-front run, direct run): typical 27 C, loop.rec_short_samples, kT/C on,
    reltol 1e-4, the same -6 dBFS tone (test_loop.tone_run's stimulus)."""
    import loop_tb as LT
    import test_loop as TL
    n = TL.N_SHORT
    front = LT.simulate_full(TL.tone(n), LT.n_bits(n), "typical", 27, "ideal", front="inbuf",
                             reltol=1e-4)
    return front, TL.tone_run(n, reltol=1e-4)


@pytest.mark.slow
def test_loop_inbuf_front():
    import loop_tb as LT
    import test_loop as TL
    a, b = loop_pair()
    n = TL.N_SHORT
    d = LT.sndr(a["bits"], n) - LT.sndr(b["bits"], n)
    assert abs(d) <= S["inbuf.loop_delta_db_max"] + 2 * S["loop.cm_sigma_diff_db"], d
    assert TL.pair_agrees(a, b), (TL.swing_stats(a), TL.swing_stats(b))


# ---------------------------------------------------------------- results
def _worst(d, key, fn=max):
    p = fn(d, key=lambda q: d[q][key])
    return p, d[p][key]


def write_results(path=os.path.join(ANALOG, "results", "inbuf.txt"), loop=True):
    full, half = thd_grid(1.0), thd_grid(0.5)
    st, nz, mx = settle_grid(), noise_grid(), mux_grid()
    lim_ron = S["switches.rc_ns_max"] * 1e-9 / (S["loop.cs_ff"] * 1e-15)
    L = ["# inbuf + inmux (analog/blocks/inbuf.py), Plan 2 Task 9. Generated by "
         "analog/blocks/test_inbuf.py",
         "# real bias block (ibn_inbuf), res corner per spice.RES_CORNER; 5 MOS corners x "
         "-40/27/125 C",
         f"# area estimate {inbuf.area_um2():.0f} um^2 (inbuf.area_um2_max "
         f"{S['inbuf.area_um2_max']:.0f}; incl. inmux, Cc {inbuf.DEFAULTS['cc_ff']:.0f} fF MOM)",
         f"# THD at VDD {VDD_RANGE} V, 1 kHz, load {S['inbuf.cl_ff']:.0f} fF: +-"
         f"{S['inbuf.guitar_vpk']} V <= {S['inbuf.thd_db_max']:.0f} dB, +-"
         f"{S['inbuf.guitar_vpk'] / 2} V <= {S['inbuf.thd_half_db_max']:.0f} dB (R5)",
         f"# settle: Cs kick (u/2) at VCM +-{S['inbuf.guitar_vpk']} V, VDD {VDD_RANGE} V, "
         f"{S['inbuf.settle_pct']} % within {S['inbuf.settle_ns_max']} ns of p1d on; noise at "
         f"VDD {VDD_NOM} V, input-referred {S['loop.band_lo_hz']:.0f} Hz-"
         f"{S['loop.band_hi_hz'] / 1e3:.0f} kHz <= {S['inbuf.noise_uvrms_max']:.0f} uV",
         f"# mux Ron over {S['switches.vmin_v']}-{S['switches.vmax_v']} V at VDD {VDD_RANGE} V "
         f"<= {lim_ron:.0f} ohm (switches.rc_ns_max / loop.cs_ff)",
         "# corner   T[C]  THD1.2[dB]  THD0.6[dB]  gain[dB]  ts+[ns]  ts-[ns]  noise[uV]  "
         "Ron_buf[ohm]  Ron_ext[ohm]  Idd[uA]  Vout-Vin[mV]"]
    ops = {p: op_point(*p) for p in GRID}
    for p in GRID:
        u = S["inbuf.guitar_vpk"]
        L.append(f"{p[0]:<8} {p[1]:>5}  {full[p]['thd_db']:10.1f}  {half[p]['thd_db']:10.1f}  "
                 f"{full[p]['gain_db']:8.4f}  {st[p + (u,)]['ts_ns']:7.1f}  "
                 f"{st[p + (-u,)]['ts_ns']:7.1f}  {nz[p]['vrms'] * 1e6:9.2f}  "
                 f"{mx[p + ('buf',)]['ron_max']:12.0f}  {mx[p + ('ext',)]['ron_max']:12.0f}  "
                 f"{ops[p]['i_dd'] * 1e6:7.0f}  {(ops[p]['v_out'] - ops[p]['v_in']) * 1e3:12.2f}")
    leak = {(c, en): op_point(c, 125, en)["i_gate"] for c in CORNERS for en in (True, False)}
    wl = max(leak, key=lambda k: abs(leak[k]))
    for lab, d, key, fn in (("THD +-1.2 V", full, "thd_db", max),
                            ("THD +-0.6 V", half, "thd_db", max),
                            ("Cs-kick settling", st, "ts_ns", max),
                            ("noise", nz, "vrms", max), ("mux Ron", mx, "ron_max", max)):
        p, v = _worst(d, key, fn)
        L.append(f"# worst {lab}: {v * (1e6 if key == 'vrms' else 1):.4g} at {p}")
    L.append(f"# input leakage at 125 C (1 Mohm to VCM), en 1/0: worst {abs(leak[wl]) * 1e12:.3g} "
             f"pA at {wl} (inbuf.leak_na_max {S['inbuf.leak_na_max']:.0f} nA)")
    L.append("# gain step (FR-13): deferred (R26), gain_sel tied low; inert: gain "
             f"{gain_db_point('typical', 27, 0):+.4f} dB at gain_sel 0, "
             f"{gain_db_point('typical', 27, 1):+.4f} dB at 1")
    ho = handover_grid()
    L.append(f"# N/P hand-over offset (R27): +-{S['inbuf.handover_sigma']:.0f} sigma = +-"
             f"{S['inbuf.handover_sigma'] * handover_sigma_v() * 1e3:.2f} mV on the PMOS pair, "
             "THD at +-1.2 V: " + ", ".join(f"{c} {v * 1e3:+.2f} mV {r['thd_db']:.1f} dB"
                                          for (c, _, v), r in ho.items()))
    if loop:
        import loop_tb as LT
        import test_loop as TL
        old, LT.CACHE_ONLY = LT.CACHE_ONLY, True
        try:
            a, b = loop_pair()
            n = TL.N_SHORT
            sa, sb = LT.sndr(a["bits"], n), LT.sndr(b["bits"], n)
            L.append(f"# loop (typical 27 C, {n} samples, kT/C on, reltol 1e-4): inbuf in front "
                     f"{sa:.2f} dB ({a['runtime_s'] / 3600:.2f} h) vs direct {sb:.2f} dB: delta "
                     f"{sa - sb:+.2f} dB (limit +-{S['inbuf.loop_delta_db_max'] + 2 * S['loop.cm_sigma_diff_db']:.1f}"
                     f", R25); swing co-metric {'PASS' if TL.pair_agrees(a, b) else 'FAIL'} "
                     "(max|x1|/mean x1/max|x2|/mean x2: front "
                     + "/".join(f"{v:.3f}" for v in TL.swing_stats(a)) + ", direct "
                     + "/".join(f"{v:.3f}" for v in TL.swing_stats(b)) + " V)")
        except LT.Pending:
            L.append("# loop with inbuf in front: PENDING (not in the cache yet)")
        finally:
            LT.CACHE_ONLY = old
    open(path, "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    write_results()
