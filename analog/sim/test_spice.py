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
    left = subprocess.run(["docker", "ps", "-q", "--filter", f"name={spice.CONTAINER_PREFIX}"],
                          capture_output=True, text=True).stdout.strip()
    assert left == ""
