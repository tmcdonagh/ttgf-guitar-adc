# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""Plan 3 Task 4: the wired analog macro. DRC, LVS, and the capacitance of its wiring."""
import os
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ANALOG = os.path.dirname(HERE)
REPO = os.path.dirname(ANALOG)
sys.path[:0] = [HERE, ANALOG, os.path.join(ANALOG, "blocks")]
import analog_top  # noqa: E402
import analog_top_layout as L  # noqa: E402
import momcap  # noqa: E402

CI_STRAY_FF = 183                      # at each plate of Ci inside its array (results/momcap.txt)
S_ROUTE_FF_MAX = 60                    # routing, switches and amplifier wiring at s1p / s1n


def script(name, *args):
    return subprocess.run([os.path.join(REPO, "scripts", name), *map(str, args)],
                          capture_output=True, text=True, timeout=1800)


@pytest.fixture(scope="module")
def gds():
    return L.generate()


@pytest.fixture(scope="module")
def caps():
    """{net: {other net: fF}}."""
    out = {}
    for pair, v in momcap.extract(*L.generate(probe=True)).items():
        a, b = tuple(pair) if len(pair) == 2 else (*pair, *pair)
        out.setdefault(a, {})[b] = out.setdefault(b, {})[a] = v
    return out


def test_supplies_touch_nothing_else():
    assert not L._conflicts()


def test_drc(gds):
    r = script("drc_block.sh", *gds)
    assert r.returncode == 0, r.stdout[-3000:]


def test_lvs(gds, tmp_path):
    (tmp_path / "ref.spice").write_text(analog_top.netlist("lvs"))
    r = script("lvs_block.sh", *gds, tmp_path / "ref.spice")
    assert r.returncode == 0, r.stdout[-3000:]


def test_lvs_sees_swapped_amplifier_inputs(gds, tmp_path):
    """The mistake that would turn the loop's feedback around, and that DRC cannot see."""
    txt = analog_top.netlist("lvs")
    bad = txt.replace("XO1 VDPWR VGND s1n s1p", "XO1 VDPWR VGND s1p s1n")
    assert bad != txt
    (tmp_path / "ref.spice").write_text(bad)
    assert script("lvs_block.sh", *gds, tmp_path / "ref.spice").returncode == 1


def test_summing_node_capacitance(caps):
    for x in "pn":
        c = caps[f"s1{x}"]
        assert sum(c.values()) - c[f"o1{x}"] - CI_STRAY_FF <= S_ROUTE_FF_MAX, x


def test_sides_are_alike(caps):
    """Total capacitance of each p node against its n twin: 5 fF where charge is kept (s, b),
    8 fF there in the second integrator (its errors are divided by the first one's gain), 10 fF
    or 5 % where the node is driven. a1 / a2 get 10 %: their pair is shorted in phase 2, so a
    mismatch there moves the common mode only."""
    for n in ("s1", "b1", "s2", "b2", "a1", "d1", "o1", "a2", "d2", "o2"):
        p, q = (sum(caps[n + x].values()) for x in "pn")
        limit = (5 if n[1] == "1" else 8) if n[0] in "sb" else max(10, (0.1 if n[0] == "a" else 0.05) * p)
        assert abs(p - q) <= limit, (n, p, q)


def test_clocks_do_not_touch_charge_nodes(caps):
    """Coupling from one clock or data net into a node that keeps charge: 3 fF at most."""
    for q in ("s1p", "s1n", "b1p", "b1n", "s2p", "s2n", "b2p", "b2n"):
        for n, v in caps[q].items():
            assert L.kind(n) != "noisy" or v <= 3, (q, n, v)


def test_wired_view_holds_the_drawn_capacitors():
    """analog_top.wired(): the arrays come from the extraction, the CMFB's caps only once."""
    txt = analog_top.wired(L.net_caps())
    top = txt[txt.index(f".subckt {analog_top.NAME} "):]
    got = {frozenset(ln.split()[1:3]): float(ln.split()[3][:-1])
           for ln in top.splitlines() if ln.startswith("Cw")}
    assert got[frozenset(("s1p", "o1p"))] == pytest.approx(2000, rel=0.02)
    assert got[frozenset(("a1n", "b1n"))] == pytest.approx(500, rel=0.02)
    assert got[frozenset(("d2p", "b2p"))] == pytest.approx(46.875, rel=0.08)
    assert 0 < got[frozenset(("o1p", "ctl1"))] < 25
    assert "Cci" not in txt and "Cp1p" not in txt


def test_layout_does_not_depend_on_hash_order():
    """The committed tile must be the one that was extracted and simulated."""
    code = ("import sys, hashlib; sys.path.insert(0, sys.argv[1]); import analog_top_layout as L; "
            "print(hashlib.sha256(repr(sorted(L.wiring().items())).encode()).hexdigest())")
    got = {subprocess.run([sys.executable, "-c", code, HERE], capture_output=True, text=True,
                          env={**os.environ, "PYTHONHASHSEED": s}).stdout.splitlines()[-1]
           for s in ("1", "2", "3")}
    assert len(got) == 1
