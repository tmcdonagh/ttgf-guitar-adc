# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""Harness smoke test: CMOS inverter at all five corners."""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))

import pytest

from spice import CORNERS
import smoke_inv


def test_corners_listed():
    assert CORNERS == ("typical", "ff", "ss", "fs", "sf")


def test_inverter_corners():
    res = smoke_inv.measure_all()
    assert set(res) == set(CORNERS)
    for c, (vth, tpd) in res.items():
        assert 1.2 < vth < 2.1, (c, vth)
        assert tpd > 0, (c, tpd)
    assert res["ff"][1] < res["ss"][1]


def test_timeout_leaves_no_container():
    import subprocess
    import spice
    net = "V1 a 0 sin(0 1 1meg)\nR1 a b 1k\nC1 b 0 1p\n.tran 1p 10\n.save v(b)\n"
    with pytest.raises(subprocess.TimeoutExpired):
        spice.run(net, timeout=5)
    # only this process's containers: a long loop campaign (Task 8) may be running beside it
    import os
    left = subprocess.run(["docker", "ps", "-q", "--filter",
                           f"name={spice.CONTAINER_PREFIX}{os.getpid()}-"],
                          capture_output=True, text=True).stdout.strip()
    assert left == ""


def test_resistor_corner_loaded():
    """ppolyf_u_1k lives in separate res_* sections; the deck pairs them with the MOS corner."""
    import spice
    for c, rc in (("typical", "res_typical"), ("ff", "res_ff"), ("ss", "res_ss"),
                  ("fs", "res_typical"), ("sf", "res_typical")):
        assert f"sm141064.ngspice' {rc}\n" in spice._deck("", c, 27, 3.3)
    assert "res_ss" in spice._deck("", "ff", 27, 3.3, res_corner="res_ss")
    with pytest.raises(ValueError):
        spice._deck("", "typical", 27, 3.3, res_corner="res_bogus")
    # a 10-square ppolyf_u_1k resistor: ~10 kohm at res_typical, +-20 % at res_ss/res_ff
    net = ("V1 a 0 1\nXR a 0 0 ppolyf_u_1k r_length=20u r_width=2u\n.op\n.save i(V1)\n")
    r = {c: 1 / -spice.run(net, corner=c)["i(v1)"][0] for c in ("typical", "ss", "ff")}
    assert 9e3 < r["typical"] < 11.5e3
    assert r["ss"] / r["typical"] == pytest.approx(1.2, abs=0.02)
    assert r["ff"] / r["typical"] == pytest.approx(0.8, abs=0.02)
