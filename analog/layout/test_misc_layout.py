# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""Plan 2 Task 12: layout of the comparator and the loop switch banks. DRC, LVS, area, and
the Task 7 comparator benches on the RC-extracted netlist."""
import os
import subprocess
import sys

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ANALOG = os.path.dirname(HERE)
REPO = os.path.dirname(ANALOG)
sys.path[:0] = [HERE, ANALOG, os.path.join(ANALOG, "blocks"), os.path.join(ANALOG, "sim")]
import bias  # noqa: E402
import bias_layout  # noqa: E402
import clockgen  # noqa: E402
import clockgen_layout  # noqa: E402
import comparator  # noqa: E402
import comparator_layout  # noqa: E402
import decap_layout  # noqa: E402
import filter_layout  # noqa: E402
import modulator  # noqa: E402
import momcap  # noqa: E402
import ota_layout  # noqa: E402
import refs  # noqa: E402
import refs_layout  # noqa: E402
import specs  # noqa: E402
import switches_layout  # noqa: E402
import test_clockgen as TK  # noqa: E402
import test_bias as TB  # noqa: E402
import test_comparator as TC  # noqa: E402
import test_refs as TR  # noqa: E402
from spice import run  # noqa: E402

S = specs.load()


def script(name, *args):
    return subprocess.run([os.path.join(REPO, "scripts", name), *map(str, args)],
                          capture_output=True, text=True, timeout=1800)


CELLS = {"infilt": lambda: (filter_layout.generate(), filter_layout.netlist()),
         "cmp": lambda: (comparator_layout.generate(), comparator.netlist()),
         "swbank1": lambda: (switches_layout.generate(1), switches_layout.netlist(1)),
         "swbank2": lambda: (switches_layout.generate(2), switches_layout.netlist(2)),
         "clkgen": lambda: (clockgen_layout.generate("clkgen"), clockgen_layout.netlist("clkgen")),
         "dacsel": lambda: (clockgen_layout.generate("dacsel"), clockgen_layout.netlist("dacsel")),
         "bias": lambda: (bias_layout.generate(), bias.netlist()),
         "refs": lambda: (refs_layout.generate(), refs.netlist()),
         "decap": lambda: (decap_layout.generate(S["decap.supply_pf"]),
                           decap_layout.netlist(S["decap.supply_pf"]))}


@pytest.fixture(scope="module", params=list(CELLS))
def cell(request):
    return CELLS[request.param]()


def test_drc(cell):
    r = script("drc_block.sh", *cell[0])
    assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-1000:]


def test_lvs(cell, tmp_path):
    (tmp_path / "ref.spice").write_text(cell[1])
    r = script("lvs_block.sh", *cell[0], tmp_path / "ref.spice")
    assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-1000:]


def test_banks_hold_every_loop_switch():
    """The banks' TGs are exactly the modulator's (same nets and phases)."""
    want = sorted(" ".join(ln.split()[1:]) for ln in modulator.netlist().splitlines()
                  if ln.startswith("XS") and ln.endswith(" tg"))
    got = sorted(" ".join(ln.split()[1:]) for k in (1, 2)
                 for ln in switches_layout.netlist(k).splitlines()
                 if ln.startswith("X") and ln.endswith(" tg"))
    assert len(want) == 26 and got == want


def test_comparator_area():
    assert ota_layout.area_um2(*comparator_layout.generate()) <= S["comparator.area_um2_max"]


def test_switch_area():
    """Both switch banks and the DAC select logic."""
    a = sum(ota_layout.area_um2(*switches_layout.generate(k)) for k in (1, 2))
    a += ota_layout.area_um2(*clockgen_layout.generate("dacsel"))
    assert a <= S["switches.area_um2_max"]


def test_switch_banks_load_p_and_n_equally():
    """int1's charge-holding nodes (OTA input s, Cs / Cdac top plate b): stray within 1 fF,
    0.2 % of Cs1, of the twin. The a and d nodes are always driven, so theirs do not matter."""
    c = momcap.extract(*switches_layout.generate(1))
    total = {}
    for pair, v in c.items():
        for n in pair:
            total[n] = total.get(n, 0) + v
    for p, n in (("b1p", "b1n"), ("s1p", "s1n")):
        assert total[p] == pytest.approx(total[n], abs=1.0), (p, total[p], total[n])


def cmp_thresholds(corner, temp, vdd, step=1e-3, span=20e-3):
    """(rising, falling) decision thresholds [V] and the slowest decision [s], from a fine
    staircase up and back down. 1 fF on op or on moves the threshold by > 15 mV, so the
    extracted wiring gives an offset of several mV that the schematic does not have."""
    n = round(span / step)
    up = [i * step for i in range(-n, n + 1)]
    vals = [-S["ota1.swing_vpk_diff"], *up, S["ota1.swing_vpk_diff"], *up[::-1]]
    dec, _ = TC.decisions(vals, corner, temp, vdd)
    bits = [b for b, _ in dec]
    rise = next((v for v, b in zip(up, bits[1:]) if b), float("inf"))
    fall = next((v for v, b in zip(up[::-1], bits[len(up) + 2:]) if not b), float("-inf"))
    assert bits[1:len(up) + 1] == sorted(bits[1:len(up) + 1]), "not monotonic going up"
    toggles = [t for (_, t), a, b in zip(dec[1:], bits, bits[1:]) if a != b]
    return rise, fall, max(toggles)


@pytest.mark.parametrize("corner,temp", [("typical", 27), ("ss", 125)])
def test_cmp_postlayout(corner, temp, monkeypatch):
    """Offset, hysteresis and decision time at the lowest supply with extracted wiring."""
    txt = ota_layout.pex_netlist(*comparator_layout.generate(), ports=comparator.PORTS)
    monkeypatch.setattr(comparator, "netlist", lambda: txt)
    rise, fall, t = cmp_thresholds(corner, temp, 3.0)
    assert max(abs(rise), abs(fall)) <= S["comparator.offset_mv_max"] * 1e-3, (rise, fall)
    # the stairs resolve one step: the thresholds sit one step apart with no hysteresis
    assert abs(rise - fall) <= S["comparator.hyst_uv_max"] * 1e-6 + 1e-9, (rise, fall)
    assert t <= S["comparator.t_ns_max"] * 1e-9, t


def test_refs_area():
    assert ota_layout.area_um2(*refs_layout.generate()) <= S["refs.area_um2_max"]


def test_decap_area():
    assert ota_layout.area_um2(*decap_layout.generate(S["decap.supply_pf"])) \
        <= S["decap.area_um2_max"]


@pytest.mark.parametrize("corner", ["typical", "ss"])
def test_decap_value(corner):
    """C = Q / V slope at VDD 3.0 V from the AC current of the block."""
    c = S["decap.supply_pf"]
    d = run(decap_layout.netlist(c) + f"V1 a 0 dc 3.0 ac 1\nX1 a 0 decap_{c:g}\n"
            ".ac lin 1 1meg 1meg\n.save i(V1)\n", corner=corner, vdd=3.0)
    assert abs(d["i(v1)"][0]) / (2 * np.pi * 1e6) >= c * 1e-12


@pytest.fixture(scope="module")
def refs_pex():
    return ota_layout.pex_netlist(*refs_layout.generate(), ports=refs.PORTS)


def test_refs_postlayout_dc(refs_pex, monkeypatch):
    """The taps keep their ratios with the extracted wire resistance."""
    monkeypatch.setattr(refs, "netlist", lambda: refs_pex)
    d = TR.dc_point("typical", 27)
    for k in ("vrefp", "vcm", "vrefn"):
        assert abs(d[f"v({k})"] - S[f"loop.{k}_v"]) <= S["refs.tol_mv"] * 1e-3, (k, d)
    assert abs((d["v(vrefp)"] + d["v(vrefn)"]) / 2 - d["v(vcm)"]) <= S["refs.cm_err_mv_max"] * 1e-3


@pytest.mark.parametrize("corner", ["typical", "ss"])
def test_refs_postlayout_recovery(corner, refs_pex, monkeypatch):
    """test_refs_recovery (bit-dependent reference error) with extracted wiring."""
    monkeypatch.setattr(refs, "netlist", lambda: refs_pex)
    bits, v = TR.kick_point(corner, 27, TR.N_REC)
    dep, _ = TR.bit_dependence(v["vrefp"] - v["vrefn"], bits)
    assert dep <= S["refs.recovery_lsb_max"] * TR.LSB_SPREAD_V, dep / TR.LSB_SPREAD_V


def test_bias_area():
    assert ota_layout.area_um2(*bias_layout.generate()) <= S["bias.area_um2_max"]


@pytest.mark.parametrize("corner", ["typical", "ss"])
def test_bias_postlayout(corner, monkeypatch):
    """With extracted wiring every output stays within bias.startup_tol_pct of the schematic's
    DC value, and the loop still starts up in time from a supply ramp."""
    ref = run(TB._tb("3.3", ".op"), corner=corner)
    txt = ota_layout.pex_netlist(*bias_layout.generate(), ports=bias.PORTS)
    monkeypatch.setattr(bias, "netlist", lambda: txt)
    monkeypatch.setattr(TB, "_tb", lambda *a, _f=TB._tb, **k: _f(*a, **k).replace(
        " @m.xb.xn1.m0[gm]", ""))                  # the extracted names differ
    t, i, op = TB.startup_point(corner, 27)
    tol = S["bias.startup_tol_pct"] / 100
    for o in TB.OUTS:
        want = -ref[f"i(vo_{o})"][0] * 1e6
        assert abs(op[o] / want - 1) <= tol, (o, op[o], want)
        ts = TB.settle_time(t, i[o], op[o], tol) * 1e6 - S["bias.vdd_ramp_us"]
        assert ts <= S["bias.startup_us_max"], (o, ts)
        print(corner, o, f"{op[o]:.2f} uA, schematic {want:.2f}, startup {ts:.1f} us")


def test_clockgen_area():
    assert ota_layout.area_um2(*clockgen_layout.generate("clkgen")) <= S["clockgen.area_um2_max"]


@pytest.mark.slow
@pytest.mark.parametrize("pt", [("typical", 27, 3.3), ("ff", -40, 3.6), ("ss", 125, 3.0)])
def test_clockgen_postlayout_nonoverlap(pt, monkeypatch):
    """The Task 7 strict minimums, 50 % maximums (3.3 V) and the phi2 window with extracted
    wiring, at the nominal point and the two extremes of the delay spread."""
    txt = ota_layout.pex_netlist(*clockgen_layout.generate("clkgen"), ports=clockgen.PORTS)
    monkeypatch.setattr(clockgen, "netlist", lambda: txt)
    r = TK.phases_point(*pt)
    print(pt, {k: round(v, 2) for k, v in r.items() if isinstance(v, float)})
    assert r["no_min"] >= S["clockgen.nonoverlap_ns_min"], r
    assert r["adv_min"] >= S["clockgen.advance_ns_min"], r
    assert r["win_min"] >= S["clockgen.window_ns_min"], r
    if pt[2] == 3.3:
        assert r["no50_max"] <= S["clockgen.nonoverlap_ns_max"], r
        assert r["adv50_max"] <= S["clockgen.advance_ns_max"], r
