# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""Probe buffer tests (Plan 2 Task 9). Limits: analog/specs.yaml probebuf.*.

    .venv/bin/pytest analog/blocks/test_probebuf.py -q
    .venv/bin/python analog/blocks/test_probebuf.py      -> analog/results/probebuf.txt

`probebuf` is fed from the real bias block (ibn_probebuf into `ibias`, resistor corner per
spice.RES_CORNER) and drives the ua[3] load: probebuf.load_kohm (demo-board pull-down) ||
probebuf.load_pf (pad estimate). Grid: 5 MOS corners x -40/27/125 C, VDD 3.0 V (where
probebuf.vout_min_v / max_v are defined).

- test_probebuf_drive_pad: en = 1. DC transfer over vout_min_v..vout_max_v: |d out / d in - 1|
  <= probebuf.gain_err_pct_max everywhere in the range; closed-loop -3 dB bandwidth at the mid
  level >= probebuf.bw_mhz_min; the load it puts on OTA1's output (AC input current at 1 MHz,
  as a capacitance) <= probebuf.cin_on_ff_max.
- test_probebuf_off_no_load: en = 0. Input capacitance (1 MHz, at vout_min_v / mid / max_v)
  <= probebuf.cin_off_ff_max, and `out` is high-Z: |out current| with out forced over
  vout_min_v..vout_max_v <= probebuf.off_leak_na_max.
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
import bias  # noqa: E402
import probebuf  # noqa: E402

S = specs.load()
TEMPS = (-40, 27, 125)
GRID = tuple((c, t) for c in CORNERS for t in TEMPS)
JOBS = 1                         # the loop campaign holds the other simulation slot
VDD = 3.0
BIAS_OUTS = ("ibn_ota1", "ibn_ota2", "ibn_inbuf", "ibn_probebuf")
F_CIN = 1e6
LO, HI = S["probebuf.vout_min_v"], S["probebuf.vout_max_v"]
MID = 0.5 * (LO + HI)


def _pmap(fn, pts):
    with ThreadPoolExecutor(max_workers=JOBS) as ex:
        return list(ex.map(fn, pts))


def _head(en):
    nodes = ["ib" if o == "ibn_probebuf" else f"bo_{o}" for o in BIAS_OUTS]
    return [probebuf.netlist(), bias.netlist(), "Xb vdd 0 " + " ".join(nodes) + " bias",
            *[f"Vbo_{o} bo_{o} 0 0.6" for o in BIAS_OUTS if o != "ibn_probebuf"],
            "Vdd vdd 0 {vdd}", f"Ven en 0 {'{vdd}' if en else 0}"]


def _load():
    return [f"Rl out 0 {S['probebuf.load_kohm']}k", f"Cl out 0 {S['probebuf.load_pf']}p"]


def drive_point(corner, temp, vdd=VDD):
    """en = 1: DC transfer (max gain error over the range, offset at MID), -3 dB bandwidth,
    input capacitance at F_CIN, supply current at MID (probebuf only)."""
    L = _head(True) + ["Vin in 0 dc 1.6", "Xp vddp 0 in out en ib probebuf", "Vddp vddp 0 {vdd}",
                       *_load(), f".dc Vin {LO - 0.05} {HI + 0.05} 0.01",
                       ".save v(in) v(out) i(vddp)"]
    d = run("\n".join(L) + "\n", corner=corner, temp=temp, vdd=vdd)
    vi, vo = d["v(in)"], d["v(out)"]
    g = np.gradient(vo, vi)
    m = (vi >= LO - 1e-9) & (vi <= HI + 1e-9)
    k = int(np.argmin(np.abs(vi - MID)))
    L = _head(True) + [f"Vin in0 0 dc {MID} ac 1", "Vsi in0 in 0", "Xp vdd 0 in out en ib probebuf",
                       *_load(), ".ac dec 40 1e3 1e9", ".save v(out) v(in) i(vsi)"]
    a = run("\n".join(L) + "\n", corner=corner, temp=temp, vdd=vdd)
    f = a["frequency"].real
    h = np.abs(a["v(out)"] / a["v(in)"])
    h0 = h[0]
    below = np.nonzero(h < h0 / np.sqrt(2))[0]
    f3 = float(f[below[0]]) if len(below) else float(f[-1])
    cin = float(np.interp(F_CIN, f, (a["i(vsi)"] / a["v(in)"]).imag) / (2 * np.pi * F_CIN))
    return dict(gain_err=float(np.max(np.abs(g[m] - 1))), offset=float(vo[k] - vi[k]),
                f3db=f3, peak_db=float(20 * np.log10(h.max() / h0)), cin_ff=cin * 1e15,
                i_dd=float(-d["i(vddp)"][k]))


def off_point(corner, temp, vdd=VDD):
    """en = 0: input capacitance [fF] at LO / MID / HI and the max |out current| [A] with out
    forced over LO..HI (no load)."""
    cins = []
    for v in (LO, MID, HI):
        L = _head(False) + [f"Vin in0 0 dc {v} ac 1", "Vsi in0 in 0",
                            "Xp vdd 0 in out en ib probebuf", *_load(),
                            f".ac lin 1 {F_CIN} {F_CIN}", ".save i(vsi) v(in)"]
        a = run("\n".join(L) + "\n", corner=corner, temp=temp, vdd=vdd)
        cins.append(float((a["i(vsi)"][0] / a["v(in)"][0]).imag / (2 * np.pi * F_CIN) * 1e15))
    L = _head(False) + [f"Vin in 0 {MID}", "Vo out 0 1.6", "Xp vdd 0 in out en ib probebuf",
                        f".dc Vo {LO} {HI} 0.05", ".save i(vo)"]
    d = run("\n".join(L) + "\n", corner=corner, temp=temp, vdd=vdd)
    return dict(cin_ff=max(cins), i_leak=float(np.max(np.abs(d["i(vo)"]))))


@functools.cache
def drive_grid():
    return dict(zip(GRID, _pmap(lambda p: drive_point(*p), GRID)))


@functools.cache
def off_grid():
    return dict(zip(GRID, _pmap(lambda p: off_point(*p), GRID)))


# ---------------------------------------------------------------- tests
def test_ports_and_area():
    txt = probebuf.netlist()
    assert txt.splitlines()[0].split() == [".subckt", "probebuf", *probebuf.PORTS]
    assert probebuf.PORTS == ("vdd", "vss", "in", "out", "en", "ibias")
    assert probebuf.area_um2() <= S["probebuf.area_um2_max"]


@pytest.mark.slow
def test_probebuf_drive_pad():
    bad = {}
    for p, r in drive_grid().items():
        if r["gain_err"] > S["probebuf.gain_err_pct_max"] / 100:
            bad[p + ("gain_err",)] = r["gain_err"]
        if r["f3db"] < S["probebuf.bw_mhz_min"] * 1e6:
            bad[p + ("f3db",)] = r["f3db"]
        if not 0 < r["cin_ff"] <= S["probebuf.cin_on_ff_max"]:
            bad[p + ("cin",)] = r["cin_ff"]
    assert not bad, bad


@pytest.mark.slow
def test_probebuf_off_no_load():
    bad = {}
    for p, r in off_grid().items():
        if r["cin_ff"] > S["probebuf.cin_off_ff_max"]:
            bad[p + ("cin",)] = r["cin_ff"]
        if r["i_leak"] > S["probebuf.off_leak_na_max"] * 1e-9:
            bad[p + ("leak",)] = r["i_leak"]
    assert not bad, bad


# ---------------------------------------------------------------- results
def write_results(path=os.path.join(ANALOG, "results", "probebuf.txt")):
    dg, og = drive_grid(), off_grid()
    L = ["# probebuf (analog/blocks/probebuf.py), Plan 2 Task 9. Generated by "
         "analog/blocks/test_probebuf.py",
         f"# real bias block (ibn_probebuf), VDD {VDD} V, load {S['probebuf.load_kohm']:.0f} "
         f"kohm || {S['probebuf.load_pf']:.0f} pF; 5 MOS corners x -40/27/125 C",
         f"# area estimate {probebuf.area_um2():.0f} um^2 (probebuf.area_um2_max "
         f"{S['probebuf.area_um2_max']:.0f})",
         f"# limits: |gain - 1| <= {S['probebuf.gain_err_pct_max']} % over {LO}-{HI} V, "
         f"f-3dB >= {S['probebuf.bw_mhz_min']} MHz, Cin on <= {S['probebuf.cin_on_ff_max']:.0f}"
         f" fF, off <= {S['probebuf.cin_off_ff_max']:.0f} fF, off |I(out)| <= "
         f"{S['probebuf.off_leak_na_max']:.0f} nA",
         "# corner   T[C]  gain_err[%]  offset[mV]  f3dB[MHz]  peak[dB]  Cin_on[fF]  "
         "Idd_on[uA]  Cin_off[fF]  I_off[nA]"]
    for p in GRID:
        r, o = dg[p], og[p]
        L.append(f"{p[0]:<8} {p[1]:>5}  {r['gain_err'] * 100:11.3f}  {r['offset'] * 1e3:10.2f}  "
                 f"{r['f3db'] / 1e6:9.2f}  {r['peak_db']:8.2f}  {r['cin_ff']:10.2f}  "
                 f"{r['i_dd'] * 1e6:10.0f}  {o['cin_ff']:11.2f}  {o['i_leak'] * 1e9:9.3f}")
    for lab, d, key, fn in (("gain error", dg, "gain_err", max), ("f-3dB", dg, "f3db", min),
                            ("Cin on", dg, "cin_ff", max), ("Cin off", og, "cin_ff", max),
                            ("off leakage", og, "i_leak", max)):
        p = fn(d, key=lambda q: d[q][key])
        L.append(f"# worst {lab}: {d[p][key]:.4g} at {p}")
    open(path, "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    write_results()
