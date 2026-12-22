# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""Plan 3 Task 1: the wiring of the whole analog macro (analog_top.py)."""
import os
import sys
from collections import Counter

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ANALOG = os.path.dirname(HERE)
sys.path[:0] = [HERE, ANALOG, os.path.join(ANALOG, "sim")]
import analog_top as A  # noqa: E402
import clockgen  # noqa: E402
import loop_tb as TB  # noqa: E402
import modulator  # noqa: E402
import specs  # noqa: E402
import spice  # noqa: E402

S = specs.load()
PRIMITIVES = ("fet_0", "ppolyf")


def flatten(text, top):
    """Leaf elements below `top`: [(model, nodes, parameters)], caps as ("C", nodes, value).
    Std cells and MOM units, which have no body here, are leaves."""
    subs, cur = {}, None
    for ln in text.splitlines():
        t = ln.split()
        if not t or t[0].startswith("*"):
            continue
        if t[0].lower() == ".subckt":
            assert t[1] not in subs, f"{t[1]} defined twice"
            cur = subs[t[1]] = (t[2:], [])
        elif t[0].lower() == ".ends":
            cur = None
        elif cur is not None:
            cur[1].append(t)
    out = []

    def walk(name, nodes, path):
        ports, body = subs[name]
        assert len(ports) == len(nodes), (path, name)
        m = dict(zip(ports, nodes))
        for t in body:
            par = tuple(sorted(x for x in t if "=" in x))
            a = [x for x in t if "=" not in x]
            n = [m.get(x, f"{path}{x}") for x in a[1:-1]]
            if a[0][0] in "Xx" and a[-1] in subs and subs[a[-1]][1]:
                walk(a[-1], n, f"{path}{a[0]}.")
            else:
                out.append((a[-1] if a[0][0] in "Xx" else a[0][0], tuple(n),
                            par or (() if a[0][0] in "Xx" else (a[-1],))))
    walk(top, subs[top][0], "")
    return out


def transistors(text):
    return Counter((m, nodes, par) for m, nodes, par in flatten(text, A.NAME)
                   if any(p in m for p in PRIMITIVES) or m.startswith("gf180mcu_fd_sc"))


def _anonymous(c):
    """Device counts without the node names."""
    return Counter(k for (m, _, par), n in c.items() for k in [(m, par)] * n)


def test_views_have_the_same_transistors():
    sim, lvs = A.netlist("sim"), A.netlist("lvs")
    # the PDK's own std cell bodies appear in the LVS view only: compare the instances
    lvs = A.strip_std_cells(lvs)
    assert _anonymous(transistors(sim)) == _anonymous(transistors(lvs))
    assert transistors(sim) == transistors(lvs)


def test_loop_is_the_simulated_modulator():
    """Apart from names, the macro's loop devices are the ones the campaign simulated."""
    mod = Counter((m, par) for m, _, par in flatten(modulator.netlist(), modulator.NAME)
                  if any(p in m for p in PRIMITIVES) or m.startswith("gf180mcu_fd_sc"))
    top = _anonymous(transistors(A.netlist("sim")))
    assert not mod - top


def test_every_pin_is_connected():
    pins = Counter(net for _, conn in A.instances().values() for net in conn.values())
    single = {n for n, k in pins.items() if k < 2 and n not in A.PORTS}
    assert single == {"qb"}                    # the unused comparator output
    assert set(A.PORTS) <= set(pins)


def test_instances_name_every_port_of_their_cell():
    ports = {}
    for ln in A.netlist("lvs").splitlines():
        if ln.startswith(".subckt"):
            t = ln.split()
            ports[t[1]] = set(t[2:])
    for inst, (cell, conn) in A.instances().items():
        assert set(conn) == ports[cell], inst


def test_supply_decap():
    units = sum(c * r for c, r in A.DECAPS)
    assert units * 100 * 3.8e-3 >= S["decap.supply_pf"]        # pF: 10 x 10 um at 3.8 fF/um^2


def deck(u_v, n, hold=8, ctl0=None, ext=False, guitar_v=None, vcm_cap=True,
         macro=None, vdd=3.3):
    """Clock held low (reset) for `hold` periods, then n bits. u_v re VCM on ua[0], or on
    ua[1] with ui[5] = 1 (guitar_v then goes to ua[0]). ctl0: start voltage of both CMFB
    control nodes. macro: netlist to use instead of the schematic."""
    t0 = hold * TB.T
    tr = t0 + TB.T_FALL0 + TB.T / 2 + TB.CHIP_SHIFT
    L = [A.INCLUDE, macro or A.netlist("sim"), "Vdd vdd 0 {vdd}",
         "Xa vdd 0 ua0 ua1 ua2 ua3 sel pen mod_clk fb bit " + A.NAME,
         f"Vsel sel 0 {vdd if ext else 0}", "Vpen pen 0 0", "Rprobe ua3 0 10k",
         f"Eg g 0 xa.vcm 0 1\nVg ua0 g {guitar_v if ext else u_v:.6g}",
         f"Vx ua1 g {u_v if ext else 0:.6g}",
         f"Vmod mod_clk 0 pulse(0 {vdd} {tr:.9g} {TB.T_EDGE:.3g} {TB.T_EDGE:.3g} "
         f"{TB.T / 2 - TB.T_EDGE:.9g} {TB.T:.9g})",
         f"Vsclk sclk 0 pulse(0 {vdd} {t0 + TB.T + TB.T_S:.9g} {TB.T_EDGE:.3g} {TB.T_EDGE:.3g} "
         f"{TB.T / 2 - TB.T_EDGE:.9g} {TB.T:.9g})"]
    if vcm_cap:
        L += [f"Rpath ua2 padx {S['refs.pad_path_r_ohm']}",
              # returned to mid-rail, so that it starts charged, as after the 0.3 s start:
              # ngspice may find its operating point with a short transient, in which 1 uF
              # behind 50 kohm would stay at 0 V
              f"Cext padx mid {S['refs.vcm_ext_uf_min']}u", f"Vmid mid 0 {vdd / 2}"]
    L += TB._codec_flop(vdd)
    if ctl0 is not None:
        L.append(f".ic v(xa.ctl1)={ctl0} v(xa.ctl2)={ctl0}")
    L += [f".options interp reltol=1e-3\n.tran {TB.T:.9g} {t0 + n * TB.T + TB.T / 4:.9g}",
          ".save v(bit) v(xa.o1p) v(xa.o1n) v(xa.o2p) v(xa.o2n) v(xa.vcm)"]
    return "\n".join(L) + "\n"


VECS = ["v(bit)", "v(xa.o1p)", "v(xa.o1n)", "v(xa.o2p)", "v(xa.o2n)", "v(xa.vcm)"]


def mean(u_v, n=160, last=96, hold=8, **kw):
    """(mean of the last bits as +-1, waveforms at the bit instants)."""
    d = spice.run_ctl(deck(u_v, n, hold, **kw), VECS, timeout=7200)
    tk = (hold + np.arange(n)) * TB.T
    v = {k: np.interp(tk, d["time"], d[k]) for k in VECS}
    return 2 * (v["v(bit)"][-last:] > 1.65).mean() - 1, v


def test_antenna_diodes_simulate():
    """The cell and its diode models load, and a pin above the supply is clamped."""
    d = spice.run(f"{A.INCLUDE}{clockgen.antenna_netlist()}Vdd vdd 0 {{vdd}}\n"
                  "Vi in 0 5\nRi in a 100k\nRb b 0 1k\n"
                  f"Xd a b vdd 0 {clockgen.ANTENNA}\n.tran 1n 10n\n")
    assert 3.6 < d["v(a)"][-1] < 4.5 and abs(d["v(b)"][-1]) < 1e-3


@pytest.mark.slow
def test_dc_transfer_sign():
    hi, lo = mean(0.5)[0], mean(-0.5)[0]
    assert hi - lo == pytest.approx(1.0 / S["loop.fs_vpk_diff"], rel=0.2), (hi, lo)


@pytest.mark.slow
@pytest.mark.parametrize("ctl0", [0.0, 3.3])
def test_starts_after_reset(ctl0):
    """From either wrong end of the CMFB control nodes the loop finds its common mode."""
    m, v = mean(0.0, n=224, ctl0=ctl0)
    for k in "12":
        cm = 0.5 * (v[f"v(xa.o{k}p)"] + v[f"v(xa.o{k}n)"])[-64:]
        assert np.abs(cm - v["v(xa.vcm)"][-64:]).max() < 0.15, (k, cm.min(), cm.max())
    assert abs(m) < 0.1, m


@pytest.mark.slow
def test_bypass_selects_ua1():
    m, _ = mean(0.5, ext=True, guitar_v=-0.5)
    assert m == pytest.approx(0.5 / S["loop.fs_vpk_diff"], abs=0.08), m


@pytest.mark.slow
def test_runs_without_vcm_cap():
    assert abs(mean(0.0, vcm_cap=False)[0]) < 0.1
