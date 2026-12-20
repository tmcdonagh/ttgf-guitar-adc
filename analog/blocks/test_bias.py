# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""Bias generator tests (Plan 2 Task 5). Limits: analog/specs.yaml bias.*.

    .venv/bin/pytest analog/blocks/test_bias.py -q        (~1.5 min)
    .venv/bin/python analog/blocks/test_bias.py           -> analog/results/bias.txt

Corners (ruling R7): every limit is asserted over the full cross of the 5 MOS corners x the
3 resistor corners (res_typical/res_ff/res_ss) = 15 points, x the temperatures (and VDD)
each test names. Nominal = typical / res_typical, 27 C, 3.3 V.

Figure of merit (rulings R6/R9): gm of a replica of the planned OTA1 input device -- a
pfet_03v3 at bias.fom_id_ua, bias.fom_gm_id (sized by devices.size_for at typical),
L = bias.fom_l_um, bulk tied to source -- biased from ibn_ota1 through the path a
folded-cascode OTA1 with a PMOS pair would use: ibn_ota1 sinks from a PMOS diode, a 1:1
PMOS tail mirror sources 80 uA into two replica devices (gates at VDD/2, drains at
FOM_VD_V). The core NMOS XN1's gm is reported only.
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
from devices import size_for  # noqa: E402
import bias  # noqa: E402

S = specs.load()
TEMPS = (-40, 27, 125)
VDDS = (3.0, 3.3, 3.6)
JOBS = 1                         # the loop campaign holds the other simulation slot
# port order contract (bias.py docstring) and the spec key of each output's current
PORTS = ("vdd", "vss", "ibn_ota1", "ibn_ota2", "ibn_inbuf", "ibn_probebuf")
NOMINAL_UA = {"ibn_ota1": S["bias.i_ota1_ua"], "ibn_ota2": S["bias.i_ota2_ua"],
              "ibn_inbuf": S["bias.i_inbuf_ua"], "ibn_probebuf": S["bias.i_probebuf_ua"]}
OUTS = PORTS[2:]
CROSS = tuple((c, rc) for c in CORNERS for rc in RES_CORNERS)       # ruling R7
NOM = ("typical", 27, "res_typical")
FOM_W = size_for("pfet_03v3", S["bias.fom_l_um"], S["bias.fom_gm_id"], S["bias.fom_id_ua"] * 1e-6)
TAIL_L = 1.0                     # replica tail mirror: pfet L 1 um at gm/ID 8 (VSD headroom)
TAIL_W = size_for("pfet_03v3", TAIL_L, 8, 2 * S["bias.fom_id_ua"] * 1e-6)
FOM_VD_V = 0.5                   # replica drains (folded-cascode folding nodes)


def _pmap(fn, pts):
    with ThreadPoolExecutor(max_workers=JOBS) as ex:
        return list(ex.map(fn, pts))


def _tb(vdd_src, analysis, vout=None, replica=False):
    """Outputs into Vo_* sources at vout; replica=True adds a second bias instance whose
    ibn_ota1 feeds the gm replica (module docstring)."""
    vout = S["bias.vout_test_v"] if vout is None else vout
    lines = [bias.netlist(), f"Vdd vdd 0 {vdd_src}",
             "Xb vdd 0 " + " ".join(f"o_{o}" for o in OUTS) + " bias"]
    lines += [f"Vo_{o} o_{o} 0 {vout}" for o in OUTS]
    save = " ".join(f"i(vo_{o})" for o in OUTS) + " i(vdd) @m.xb.xn1.m0[gm]"
    if replica:
        lines += ["Xr vdd 0 pd r2 r3 r4 bias", "Vr2 r2 0 0.6", "Vr3 r3 0 0.6", "Vr4 r4 0 0.6",
                  f"XPD pd pd vdd vdd pfet_03v3 w={TAIL_W:.2f}u l={TAIL_L}u",
                  f"XPT tail pd vdd vdd pfet_03v3 w={TAIL_W:.2f}u l={TAIL_L}u",
                  f"XPA da g tail tail pfet_03v3 w={FOM_W:.2f}u l={S['bias.fom_l_um']}u",
                  f"XPB db g tail tail pfet_03v3 w={FOM_W:.2f}u l={S['bias.fom_l_um']}u",
                  "Bg g 0 v=v(vdd)/2", f"Vda da 0 {FOM_VD_V}", f"Vdb db 0 {FOM_VD_V}"]
        save += " @m.xpa.m0[gm] i(vda) v(tail)"
    lines += [analysis, ".save " + save]
    return "\n".join(lines) + "\n"


def dc_point(corner, temp, res_corner=None):
    """Output currents [uA] (sink, positive) vs VDD 3.0/3.3/3.6, replica gm [uS], core
    XN1 gm [uS], supply current of one bias instance."""
    d = run(_tb("{vdd}", f".dc Vdd {VDDS[0]} {VDDS[-1]} 0.3", replica=True), corner=corner,
            temp=temp, res_corner=res_corner)
    out = {o: -d[f"i(vo_{o})"] * 1e6 for o in OUTS}
    out["gm_fom_us"] = np.abs(d["@m.xpa.m0[gm]"]) * 1e6
    out["id_fom_ua"] = np.abs(d["i(vda)"]) * 1e6
    out["v_tail"] = d["v(tail)"]
    out["gm_core_us"] = np.abs(d["@m.xb.xn1.m0[gm]"]) * 1e6
    return out


def spread_grid():
    """{(corner, temp, res_corner): dc_point} over CROSS x TEMPS."""
    pts = [(c, t, rc) for c, rc in CROSS for t in TEMPS]
    return {pt: r for pt, r in zip(pts, _pmap(lambda p: dc_point(*p), pts))}


def startup_point(corner, temp, res_corner=None):
    """Output currents after a 0 -> 3.3 V ramp from the all-zero state; returns
    (t [s], {out: I [uA]}, {out: DC .op value [uA]})."""
    ramp = S["bias.vdd_ramp_us"]
    tstop = S["bias.startup_us_max"] + 30
    tr = run(_tb(f"pwl(0 0 {ramp}u 3.3)", f".tran 20n {tstop}u"), corner=corner, temp=temp,
             vdd=3.3, res_corner=res_corner)
    op = run(_tb("3.3", ".op"), corner=corner, temp=temp, vdd=3.3, res_corner=res_corner)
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


def startup_grid():
    pts = [(c, t, rc) for c, rc in CROSS for t in TEMPS]
    return dict(zip(pts, _pmap(lambda p: startup_point(*p), pts)))


@pytest.fixture(scope="module")
def startup():
    return startup_grid()


@pytest.mark.slow
def test_bias_startup(startup):
    """VDD 0 -> 3.3 V in bias.vdd_ramp_us; every output within +-bias.startup_tol_pct of
    its DC value by bias.startup_us_max, over the 15-point corner cross x -40/27/125 C, and
    the DC value is the running state (not the zero-current one)."""
    tol = S["bias.startup_tol_pct"] / 100
    for (c, temp, rc), (t, i_tr, i_op) in startup.items():
        for o in OUTS:
            assert i_op[o] > 0.4 * NOMINAL_UA[o], (c, temp, rc, o, i_op[o])
            final = i_tr[o][-1]
            assert final == pytest.approx(i_op[o], rel=0.01), (c, temp, rc, o)
            ts = settle_time(t, i_tr[o], i_op[o], tol)
            assert ts <= S["bias.startup_us_max"] * 1e-6, (c, temp, rc, o, ts)


@pytest.fixture(scope="module")
def grid():
    return spread_grid()


@pytest.mark.slow
def test_fom_replica_density(grid):
    """The replica sits at its planned operating point at nominal: ID within 5 % of
    bias.fom_id_ua and gm/ID within 10 % of bias.fom_gm_id."""
    d = grid[NOM]
    i, g = d["id_fom_ua"][VDDS.index(3.3)], d["gm_fom_us"][VDDS.index(3.3)]
    assert i == pytest.approx(S["bias.fom_id_ua"], rel=0.05)
    assert g / i == pytest.approx(S["bias.fom_gm_id"], rel=0.10)


@pytest.mark.slow
def test_bias_spread(grid):
    """Rulings R6/R9/R7: gm of the OTA1 input-device replica (fed from ibn_ota1 through the
    PMOS tail mirror) within bias.spread_pct_max of its nominal value over the 15-point
    corner cross x -40/27/125 C x VDD 3.0/3.3/3.6."""
    lim = S["bias.spread_pct_max"] / 100
    g0 = grid[NOM]["gm_fom_us"][VDDS.index(3.3)]
    worst = max(float(np.max(np.abs(d["gm_fom_us"] / g0 - 1))) for d in grid.values())
    assert worst <= lim, f"worst gm spread {worst:.1%}"


@pytest.mark.slow
def test_bias_current_spread(grid):
    """Rulings R6/R7: raw output currents vs their spec value over the same grid, within
    -bias.i_spread_lo_pct_max / +bias.i_spread_hi_pct_max."""
    lo, hi = S["bias.i_spread_lo_pct_max"] / 100, S["bias.i_spread_hi_pct_max"] / 100
    for pt, d in grid.items():
        for o in OUTS:
            r = d[o] / NOMINAL_UA[o] - 1
            assert r.min() >= -lo and r.max() <= hi, (pt, o, r.min(), r.max())


# ---------------------------------------------------------------- results
def write_results(path=os.path.join(ANALOG, "results", "bias.txt")):
    tol = S["bias.startup_tol_pct"] / 100
    v3 = VDDS.index(3.3)
    L = ["# bias (analog/blocks/bias.py), Plan 2 Task 5. Generated by analog/blocks/test_bias.py",
         f"# outputs measured at Vout = {S['bias.vout_test_v']} V; I in uA (sink); full MOS x "
         "resistor corner cross (ruling R7)",
         f"# area estimate {bias.area_um2():.0f} um^2 (bias.area_um2_max {S['bias.area_um2_max']:.0f})",
         f"# gm FOM replica (rulings R6/R9): pfet_03v3 W {FOM_W:.1f} / L {S['bias.fom_l_um']} um "
         f"at {S['bias.fom_id_ua']:.0f} uA, gm/ID {S['bias.fom_gm_id']} (typical), bulk = source; "
         f"tail mirror pfet W {TAIL_W:.1f} / L {TAIL_L} um from ibn_ota1",
         "", "## spread over VDD 3.0/3.3/3.6 (min..max): I/I_nom - 1 per output, replica gm, "
         "core XN1 gm (reported only), replica tail node",
         "# corner  res_corner   T[C]  " + "  ".join(f"{o:>17s}" for o in OUTS)
         + "      gm_FOM vs nom    gm_XN1 vs nom  Vtail_min[V]"]
    grid = spread_grid()
    g0, x0 = grid[NOM]["gm_fom_us"][v3], grid[NOM]["gm_core_us"][v3]
    ilo = ihi = glo = ghi = xlo = xhi = 0.0
    for (c, t, rc), d in grid.items():
        cells = []
        for o in OUTS:
            r = d[o] / NOMINAL_UA[o] - 1
            ilo, ihi = min(ilo, r.min()), max(ihi, r.max())
            cells.append(f"{r.min():+7.1%}..{r.max():+7.1%}")
        g, x = d["gm_fom_us"] / g0 - 1, d["gm_core_us"] / x0 - 1
        glo, ghi, xlo, xhi = min(glo, g.min()), max(ghi, g.max()), min(xlo, x.min()), max(xhi, x.max())
        L.append(f"{c:8s}  {rc:11s}  {t:4d}  " + "  ".join(cells)
                 + f"   {g.min():+6.1%}..{g.max():+6.1%}  {x.min():+6.1%}..{x.max():+6.1%}"
                 f"  {d['v_tail'].min():6.3f}")
    gl, il, ih = S["bias.spread_pct_max"], S["bias.i_spread_lo_pct_max"], S["bias.i_spread_hi_pct_max"]
    L += [f"# nominal: replica gm {g0:.1f} uS, ID {grid[NOM]['id_fom_ua'][v3]:.1f} uA; "
          f"XN1 gm {x0:.1f} uS",
          f"# replica gm spread {glo:+.1%} .. {ghi:+.1%} (bias.spread_pct_max +-{gl:.0f} %: "
          f"{'PASS' if max(-glo, ghi) <= gl / 100 else 'FAIL'})",
          f"# output current spread {ilo:+.1%} .. {ihi:+.1%} (-{il:.0f} / +{ih:.0f} %: "
          f"{'PASS' if -ilo <= il / 100 and ihi <= ih / 100 else 'FAIL'})",
          f"# core XN1 gm spread {xlo:+.1%} .. {xhi:+.1%} (reported only)"]
    L += ["", "## startup: VDD 0 -> 3.3 V in "
          f"{S['bias.vdd_ramp_us']:.0f} us; t to within +-{S['bias.startup_tol_pct']:.0f} % "
          "of the DC value (worst output), DC ibn_ota1",
          "# corner  res_corner   T[C]  t_settle[us]  ibn_ota1_dc[uA]"]
    for (c, t, rc), (tt, i_tr, i_op) in startup_grid().items():
        ts = max(settle_time(tt, i_tr[o], i_op[o], tol) for o in OUTS)
        L.append(f"{c:8s}  {rc:11s}  {t:4d}  {ts * 1e6:10.2f}  {i_op['ibn_ota1']:10.2f}")
    d = run(_tb("3.3", ".op"))
    L += ["", f"## supply current of one bias instance (typical 27 C 3.3 V, outputs excluded): "
          f"{-d['i(vdd)'][0] * 1e6:.1f} uA",
          "", "## compliance: ibn_ota1 [uA] vs Vout (typical 27 C 3.3 V)"]
    for v in (0.1, 0.2, 0.3, 0.4, 0.6, 1.0, 2.0, 3.0):
        d = run(_tb("3.3", ".op", vout=v))
        L.append(f"  Vout {v:4.2f} V: {-d['i(vo_ibn_ota1)'][0] * 1e6:7.2f}")
    open(path, "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    write_results()
