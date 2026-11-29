# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""Bias generator tests (Plan 2 Task 5). Limits: analog/specs.yaml bias.*.

    .venv/bin/pytest analog/blocks/test_bias.py -q        (~1 min)
    .venv/bin/python analog/blocks/test_bias.py           -> analog/results/bias.txt

Corners: the five MOS corners, each with its matched resistor corner (spice.RES_CORNER:
typical/ff/ss -> res_typical/res_ff/res_ss, fs/sf -> res_typical). The spread table in
bias.txt also crosses every MOS corner with every resistor corner (reported, not asserted).
"""
import os
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ANALOG = os.path.dirname(HERE)
sys.path[:0] = [HERE, ANALOG, os.path.join(ANALOG, "sim")]

import specs  # noqa: E402
from spice import CORNERS, RES_CORNERS, run  # noqa: E402
import bias  # noqa: E402

S = specs.load()
TEMPS = (-40, 27, 125)
VDDS = (3.0, 3.3, 3.6)
JOBS = 2                         # repo rule: <= 2 concurrent sims
# port order contract (bias.py docstring) and the spec key of each output's current
PORTS = ("vdd", "vss", "ibn_ota1", "ibn_ota2", "ibn_inbuf", "ibn_probebuf")
NOMINAL_UA = {"ibn_ota1": S["bias.i_ota1_ua"], "ibn_ota2": S["bias.i_ota2_ua"],
              "ibn_inbuf": S["bias.i_inbuf_ua"], "ibn_probebuf": S["bias.i_probebuf_ua"]}
OUTS = PORTS[2:]


def _pmap(fn, pts):
    with ThreadPoolExecutor(max_workers=JOBS) as ex:
        return list(ex.map(fn, pts))


def _tb(vdd_src, analysis, vout=None):
    vout = S["bias.vout_test_v"] if vout is None else vout
    lines = [bias.netlist(), f"Vdd vdd 0 {vdd_src}",
             "Xb vdd 0 " + " ".join(f"o_{o}" for o in OUTS) + " bias"]
    lines += [f"Vo_{o} o_{o} 0 {vout}" for o in OUTS]
    lines += [analysis, ".save " + " ".join(f"i(vo_{o})" for o in OUTS)
              + " i(vdd) @m.xb.xn1.m0[gm] @m.xb.xn1.m0[id]"]
    return "\n".join(lines) + "\n"


def dc_point(corner, temp, res_corner=None):
    """Output currents [uA] (sink, positive) vs VDD 3.0/3.3/3.6, plus core gm [uS]."""
    d = run(_tb("{vdd}", f".dc Vdd {VDDS[0]} {VDDS[-1]} 0.3"), corner=corner, temp=temp,
            res_corner=res_corner)
    out = {o: -d[f"i(vo_{o})"] * 1e6 for o in OUTS}
    out["gm_core_us"] = np.abs(d["@m.xb.xn1.m0[gm]"]) * 1e6
    out["idd_ua"] = -d["i(vdd)"] * 1e6
    return out


def spread_grid(res_cross=False):
    pts = [(c, t, rc) for c in CORNERS for t in TEMPS
           for rc in (RES_CORNERS if res_cross else (None,))]
    return {pt: r for pt, r in zip(pts, _pmap(lambda p: dc_point(*p), pts))}


def startup_point(corner, temp):
    """Output currents after a 0 -> 3.3 V ramp from the all-zero state; returns
    (t [s], {out: I [uA]}, {out: DC .op value [uA]})."""
    ramp = S["bias.vdd_ramp_us"]
    tstop = S["bias.startup_us_max"] + 30
    tr = run(_tb(f"pwl(0 0 {ramp}u 3.3)", f".tran 20n {tstop}u"), corner=corner, temp=temp,
             vdd=3.3)
    op = run(_tb("3.3", ".op"), corner=corner, temp=temp, vdd=3.3)
    i_tr = {o: -tr[f"i(vo_{o})"] * 1e6 for o in OUTS}
    i_op = {o: float(-op[f"i(vo_{o})"][0] * 1e6) for o in OUTS}
    return tr["time"], i_tr, i_op


def settle_time(t, i, final, tol):
    """Last time |i/final - 1| > tol (0 if never)."""
    bad = np.nonzero(np.abs(i / final - 1) > tol)[0]
    return 0.0 if len(bad) == 0 else float(t[min(bad[-1] + 1, len(t) - 1)])


# ---------------------------------------------------------------- tests
def test_ports_and_defaults():
    txt = bias.netlist()
    assert txt.splitlines()[0].split() == [".subckt", "bias", *PORTS]
    assert txt.rstrip().endswith(".ends bias")
    assert isinstance(bias.DEFAULTS, dict) and bias.DEFAULTS
    assert bias.area_um2() <= S["bias.area_um2_max"]


def test_nominal_currents():
    """Typical, 27 C, 3.3 V: each output within 5 % of its spec current (the core is
    trimmed to bias.iref_ua by the resistor length)."""
    d = dc_point("typical", 27)
    for o in OUTS:
        assert d[o][1] == pytest.approx(NOMINAL_UA[o], rel=S["bias.startup_tol_pct"] / 100), o


@pytest.fixture(scope="module")
def startup():
    pts = [(c, t) for c in CORNERS for t in TEMPS]
    return dict(zip(pts, _pmap(lambda p: startup_point(*p), pts)))


def test_bias_startup(startup):
    """VDD 0 -> 3.3 V in bias.vdd_ramp_us; every output within +-bias.startup_tol_pct of
    its DC value by bias.startup_us_max, at all corners and -40/27/125 C, and the DC value
    is the running state (not the zero-current one)."""
    tol = S["bias.startup_tol_pct"] / 100
    for (c, temp), (t, i_tr, i_op) in startup.items():
        for o in OUTS:
            assert i_op[o] > 0.4 * NOMINAL_UA[o], (c, temp, o, i_op[o])
            final = i_tr[o][-1]
            assert final == pytest.approx(i_op[o], rel=0.01), (c, temp, o)
            ts = settle_time(t, i_tr[o], i_op[o], tol)
            assert ts <= S["bias.startup_us_max"] * 1e-6, (c, temp, o, ts)


@pytest.fixture(scope="module")
def grid():
    return spread_grid()


def test_bias_spread(grid):
    """Ruling R6: the constant-gm figure of merit -- gm of the core reference NMOS XN1
    (carries iref, which every output mirrors) -- within bias.spread_pct_max of its typical
    27 C 3.3 V value over the 5 corners x -40/27/125 C x VDD 3.0/3.3/3.6."""
    lim = S["bias.spread_pct_max"] / 100
    g0 = grid[("typical", 27, None)]["gm_core_us"][VDDS.index(3.3)]
    worst = max(float(np.max(np.abs(d["gm_core_us"] / g0 - 1))) for d in grid.values())
    assert worst <= lim, f"worst gm spread {worst:.1%}"


def test_bias_current_spread(grid):
    """Ruling R6: raw output currents vs their spec value over the same grid, within
    -bias.i_spread_lo_pct_max / +bias.i_spread_hi_pct_max."""
    lo, hi = S["bias.i_spread_lo_pct_max"] / 100, S["bias.i_spread_hi_pct_max"] / 100
    for pt, d in grid.items():
        for o in OUTS:
            r = d[o] / NOMINAL_UA[o] - 1
            assert r.min() >= -lo and r.max() <= hi, (pt, o, r.min(), r.max())


# ---------------------------------------------------------------- results
def write_results(path=os.path.join(ANALOG, "results", "bias.txt")):
    tol = S["bias.startup_tol_pct"] / 100
    L = ["# bias (analog/blocks/bias.py), Plan 2 Task 5. Generated by analog/blocks/test_bias.py",
         f"# outputs measured at Vout = {S['bias.vout_test_v']} V; I in uA (sink); "
         "res corner matched per spice.RES_CORNER unless named",
         f"# area estimate {bias.area_um2():.0f} um^2 (bias.area_um2_max {S['bias.area_um2_max']:.0f})",
         "", "## spread: I/I_nom - 1 over VDD 3.0/3.3/3.6 (min..max), core gm, supply current",
         "# corner  res_corner   T[C]  " + "  ".join(f"{o:>17s}" for o in OUTS)
         + "   gm_core[uS]  Idd[uA]@3.3"]
    grid = spread_grid(res_cross=True)
    from spice import RES_CORNER
    lo, hi, glo, ghi = 1e9, -1e9, 1e9, -1e9
    gnom = grid[("typical", 27, "res_typical")]["gm_core_us"][1]
    for (c, t, rc), d in grid.items():
        cells = []
        for o in OUTS:
            r = d[o] / NOMINAL_UA[o] - 1
            cells.append(f"{r.min():+7.1%}..{r.max():+7.1%}")
        g = d["gm_core_us"]
        matched = rc == RES_CORNER[c]
        if matched:
            lo = min(lo, min(float((d[o] / NOMINAL_UA[o] - 1).min()) for o in OUTS))
            hi = max(hi, max(float((d[o] / NOMINAL_UA[o] - 1).max()) for o in OUTS))
            glo, ghi = min(glo, g.min() / gnom - 1), max(ghi, g.max() / gnom - 1)
        L.append(f"{c:8s}  {rc:11s}{'*' if matched else ' '} {t:4d}  " + "  ".join(cells)
                 + f"   {g[1]:9.1f}   {d['idd_ua'][1]:7.1f}")
    ilo, ihi = S["bias.i_spread_lo_pct_max"], S["bias.i_spread_hi_pct_max"]
    gl = S["bias.spread_pct_max"]
    L += [f"# * = matched resistor corner. Matched-corner output current spread {lo:+.1%} .. "
          f"{hi:+.1%} (ruling R6 limits -{ilo:.0f} / +{ihi:.0f} %: "
          f"{'PASS' if -lo <= ilo / 100 and hi <= ihi / 100 else 'FAIL'})",
          f"# core gm (XN1) spread at matched corners {glo:+.1%} .. {ghi:+.1%} "
          f"(bias.spread_pct_max +-{gl:.0f} %, ruling R6: "
          f"{'PASS' if max(-glo, ghi) <= gl / 100 else 'FAIL'})"]
    L += ["", "## startup: VDD 0 -> 3.3 V in "
          f"{S['bias.vdd_ramp_us']:.0f} us; t to within +-{S['bias.startup_tol_pct']:.0f} % "
          "of the DC value (worst output), DC ibn_ota1",
          "# corner   T[C]  t_settle[us]  ibn_ota1_dc[uA]"]
    pts = [(c, t) for c in CORNERS for t in TEMPS]
    for (c, t), (tt, i_tr, i_op) in zip(pts, _pmap(lambda p: startup_point(*p), pts)):
        ts = max(settle_time(tt, i_tr[o], i_op[o], tol) for o in OUTS)
        L.append(f"{c:8s}  {t:4d}  {ts * 1e6:10.2f}  {i_op['ibn_ota1']:10.2f}")
    L += ["", "## compliance: ibn_ota1 [uA] vs Vout (typical 27 C 3.3 V)"]
    for v in (0.1, 0.2, 0.3, 0.4, 0.6, 1.0, 2.0, 3.0):
        d = run(_tb("3.3", ".op", vout=v))
        L.append(f"  Vout {v:4.2f} V: {-d['i(vo_ibn_ota1)'][0] * 1e6:7.2f}")
    open(path, "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    write_results()
