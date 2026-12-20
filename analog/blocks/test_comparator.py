# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""Comparator tests (Plan 2 Task 7). Limits: analog/specs.yaml comparator.*.

    .venv/bin/pytest analog/blocks/test_comparator.py -q
    .venv/bin/python analog/blocks/test_comparator.py      -> analog/results/comparator.txt

Testbench: `cmp` clocked by an ideal pulse at loop.fs_hz (high = evaluate, the phi1 half;
clockgen.edge_ns edges). The inputs are VCM +- v/2 about VCM = VDD/2, with v changing in
the middle of each reset half. q / qb each drive comparator.load_ff. The decision of
cycle n is the level of q at the end of its evaluate half. Its resolution time runs from
the clk 50 % rise to the 50 % crossing of q or qb, whichever moves first. A cycle
whose decision equals the previous one has no crossing, so the sequences always alternate
the expected bit.
Grid: the 5 MOS corners x -40/27/125 C at VDD 3.3 V, and at VDD 3.0 V for half bias.

- test_comparator_resolution: +-comparator.res_uv, alternating, resolves correctly
  within comparator.t_ns_max.
- test_comparator_hysteresis: memory of the previous decision. Each ladder value v (1 uV
  .. 1 mV) is tried right after a full-swing decision of the opposite sign (+-
  ota1.swing_vpk_diff, the int2 range), in both directions. The hysteresis bound is the
  smallest ladder v at which every v' >= v still resolves correctly. It must be below
  comparator.hyst_uv_max.
- test_comparator_half_bias: the StrongARM is dynamic and self-biased. It has no bias
  port and no static current path, so the "-50 % bias" case of the other blocks has no
  meaning here (ruling R17). The test pins that by construction (`cmp` has no bias port).
  It then re-runs the resolution check at the weakest drive the comparator can see, VDD
  3.0 V, at every corner and temperature.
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
import comparator  # noqa: E402

S = specs.load()
TEMPS = (-40, 27, 125)
GRID = tuple((c, t) for c in CORNERS for t in TEMPS)
JOBS = 1                         # the loop campaign holds the other simulation slot
T_CLK = 1 / S["loop.fs_hz"]
T_HALF = T_CLK / 2
T_EDGE = S["clockgen.edge_ns"] * 1e-9
T0 = 5e-9                        # first clk rise
LADDER_UV = (1000, 500, 200, 100, 50, 20, 10, 5, 2, 1)


def _pmap(fn, pts):
    with ThreadPoolExecutor(max_workers=JOBS) as ex:
        return list(ex.map(fn, pts))


def _pwl(values):
    """Differential input: values[n] during cycle n, switched mid-reset (T0 + n T + 3T/4)."""
    pts = [(0.0, values[0])]
    for n in range(1, len(values)):
        tc = T0 + (n - 1) * T_CLK + 0.75 * T_CLK
        pts += [(tc, values[n - 1]), (tc + T_EDGE, values[n])]
    return " ".join(f"{t:.6e} {v:.9e}" for t, v in pts)


def _tb(values):
    n = len(values)
    L = [comparator.netlist(), "Vdd vdd 0 {vdd}", "Vvd vd 0 pwl(" + _pwl(values) + ")",
         "Bp inp 0 v={vdd/2}+0.5*v(vd)", "Bn inn 0 v={vdd/2}-0.5*v(vd)",
         f"Vck clk 0 pulse(0 {{vdd}} {T0 - T_EDGE / 2} {T_EDGE} {T_EDGE} "
         f"{T_HALF - T_EDGE} {T_CLK})",
         "Xc vdd 0 inp inn clk q qb cmp",
         f"Cq q 0 {S['comparator.load_ff']}f", f"Cqb qb 0 {S['comparator.load_ff']}f",
         ".options reltol=1e-5",
         f".tran 20p {T0 + n * T_CLK}", ".save v(q) v(qb) v(clk) i(vdd)"]
    return "\n".join(L) + "\n"


def _cross(t, v, th, t0, t1):
    """First crossing of th (either direction) in [t0, t1], or None."""
    w = np.nonzero((t >= t0) & (t <= t1))[0]
    if len(w) < 2:
        return None
    s = v[w] > th
    k = np.nonzero(s[1:] != s[:-1])[0]
    if len(k) == 0:
        return None
    i = w[k[0]]
    return float(t[i] + (th - v[i]) * (t[i + 1] - t[i]) / (v[i + 1] - v[i]))


def decisions(values, corner, temp, vdd=3.3):
    """Per cycle: (decided bit, resolution time [s] or inf if q never moved), and the
    average supply power [W]."""
    d = run(_tb(values), corner=corner, temp=temp, vdd=vdd)
    t, q, qb = d["time"], d["v(q)"], d["v(qb)"]
    out = []
    for n in range(len(values)):
        tr = T0 + n * T_CLK
        te = tr + T_HALF - T_EDGE
        bit = int(np.interp(te, t, q) > vdd / 2)
        tq = [x for x in (_cross(t, q, vdd / 2, tr, te), _cross(t, qb, vdd / 2, tr, te))
              if x is not None]
        out.append((bit, (min(tq) - tr) if tq else np.inf))
    m = t >= T0
    p = float(-np.trapezoid(d["i(vdd)"][m], t[m]) / (t[m][-1] - t[m][0]) * vdd)
    return out, p


def _alternating(v, n=6):
    """Prime with a full swing of the opposite sign, then +-v alternating."""
    return [-S["ota1.swing_vpk_diff"]] + [v if k % 2 == 0 else -v for k in range(n)]


def resolution(corner, temp, vdd=3.3):
    vals = _alternating(S["comparator.res_uv"] * 1e-6)
    dec, p = decisions(vals, corner, temp, vdd)
    exp = [int(v > 0) for v in vals]
    ok = all(b == e for (b, _), e in zip(dec[1:], exp[1:]))
    return dict(ok=ok, t_max=max(tr for _, tr in dec[1:]), p=p)


def hysteresis(corner, temp, vdd=3.3):
    big = S["ota1.swing_vpk_diff"]
    vals = []
    for v in LADDER_UV:
        vals += [big, -v * 1e-6, -big, v * 1e-6]
    dec, _ = decisions(vals, corner, temp, vdd)
    good = {}
    for k, v in enumerate(LADDER_UV):
        b = [x[0] for x in dec[4 * k:4 * k + 4]]
        good[v] = b == [1, 0, 0, 1]
    bound = None
    for v in LADDER_UV:                    # descending: smallest v with all v' >= v correct
        if not good[v]:
            break
        bound = v
    return dict(bound_uv=bound if bound is not None else np.inf, good=good)


@functools.cache
def res_grid(vdd=3.3):
    return dict(zip(GRID, _pmap(lambda p: resolution(*p, vdd=vdd), GRID)))


@functools.cache
def hyst_grid():
    return dict(zip(GRID, _pmap(lambda p: hysteresis(*p), GRID)))


# ---------------------------------------------------------------- tests
def test_ports_and_area():
    txt = comparator.netlist()
    assert txt.splitlines()[0].split() == [".subckt", "cmp", *comparator.PORTS]
    assert comparator.PORTS == ("vdd", "vss", "inp", "inn", "clk", "q", "qb")
    assert comparator.area_um2() <= S["comparator.area_um2_max"]


@pytest.mark.slow
def test_comparator_resolution():
    bad = {p: r for p, r in res_grid().items()
           if not r["ok"] or r["t_max"] > S["comparator.t_ns_max"] * 1e-9}
    assert not bad, bad


@pytest.mark.slow
def test_comparator_hysteresis():
    bad = {p: r for p, r in hyst_grid().items()
           if not r["bound_uv"] < S["comparator.hyst_uv_max"]}
    assert not bad, bad


@pytest.mark.slow
def test_comparator_half_bias():
    """Self-biased StrongARM: no bias port (nothing a -50 % bias could starve); the
    resolution spec still holds at the lowest supply, VDD 3.0 V, everywhere."""
    assert not any("bias" in p or p.startswith("ib") for p in comparator.PORTS)
    bad = {p: r for p, r in res_grid(3.0).items()
           if not r["ok"] or r["t_max"] > S["comparator.t_ns_max"] * 1e-9}
    assert not bad, bad


# ---------------------------------------------------------------- results
def write_results(path=os.path.join(ANALOG, "results", "comparator.txt")):
    r33, r30, hy = res_grid(), res_grid(3.0), hyst_grid()
    L = ["# comparator (analog/blocks/comparator.py), Plan 2 Task 7. Generated by "
         "analog/blocks/test_comparator.py",
         f"# StrongARM + matched inverters + NOR SR latch; clocked at loop.fs_hz, q/qb load "
         f"{S['comparator.load_ff']:.0f} fF; grid 5 MOS corners x -40/27/125 C",
         f"# area estimate {comparator.area_um2():.0f} um^2 (comparator.area_um2_max "
         f"{S['comparator.area_um2_max']:.0f})",
         f"# +-{S['comparator.res_uv']:.0f} uV alternating: resolution time = clk 50 % -> "
         f"q/qb 50 % (comparator.t_ns_max {S['comparator.t_ns_max']:.0f} ns)",
         "# hysteresis bound: smallest ladder input (uV) still resolved after an opposite "
         f"+-{S['ota1.swing_vpk_diff']} V decision (comparator.hyst_uv_max "
         f"{S['comparator.hyst_uv_max']:.0f})",
         "# corner   T[C]  ok3.3  t_res3.3[ns]  ok3.0  t_res3.0[ns]  hyst_bound[uV]  "
         "P_avg3.3[uW]"]
    for p in GRID:
        a, b, h = r33[p], r30[p], hy[p]
        L.append(f"{p[0]:<8} {p[1]:>5}  {str(a['ok']):>5}  {a['t_max'] * 1e9:12.3f}  "
                 f"{str(b['ok']):>5}  {b['t_max'] * 1e9:12.3f}  {h['bound_uv']:14}  "
                 f"{a['p'] * 1e6:12.1f}")
    w = max(GRID, key=lambda p: r30[p]["t_max"])
    L.append(f"# worst resolution time {r30[w]['t_max'] * 1e9:.3f} ns at {w[0]} {w[1]} C "
             f"VDD 3.0 V; worst hysteresis bound "
             f"{max(h['bound_uv'] for h in hy.values())} uV")
    open(path, "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    write_results()
