# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""Plan 3 Task 3: placement of the analog blocks."""
import itertools
import os
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ANALOG = os.path.dirname(HERE)
REPO = os.path.dirname(ANALOG)
sys.path[:0] = [HERE, ANALOG, os.path.join(ANALOG, "blocks")]
import analog_top  # noqa: E402
import floorplan as F  # noqa: E402

DIGITAL_X = 256.48                     # left edge of codec_core in the tile


def test_every_instance_is_placed():
    assert set(F.PLACE) == set(analog_top.instances())


def test_pins_match_the_netlist():
    for inst, (_, conn) in analog_top.instances().items():
        assert set(F.pins(inst)) == set(conn), inst


def gap(a, b):
    dx = max(a[0] - b[2], b[0] - a[2])
    dy = max(a[1] - b[3], b[1] - a[3])
    return max(dx, dy)


def test_spacing():
    """1.5 um between blocks: wells of one potential need 0.6 um, native implants 2 um less
    the block's own margin."""
    boxes = {i: F.box(i) for i in F.PLACE}
    close = {(a, b): round(gap(boxes[a], boxes[b]), 3)
             for a, b in itertools.combinations(boxes, 2) if gap(boxes[a], boxes[b]) < 1.5}
    assert not close


def test_inside_the_strip():
    """All but the ESD protection, which belongs below, between the pad and the buffer."""
    assert F.box("XESD")[1] >= 1.4
    for i in set(F.PLACE) - {"XESD"}:
        x0, y0, x1, y1 = F.box(i)
        assert x0 >= F.CORE[0] and y0 >= F.CORE[1] and x1 <= F.CORE[2] and y1 <= F.CORE[3], i


def test_quiet_blocks_keep_away_from_the_digital_macro():
    for i in F.PLACE:
        if i in ("XREF", "XIN") or i.startswith("XA"):
            assert DIGITAL_X - F.box(i)[2] >= 12, i


def test_integrator_sides_mirror_each_other():
    """The p and n capacitor arrays sit mirrored (Cdac2 one above the other)."""
    for a, b, axis, turn in (("XA1p", "XA1n", 1, "MY"), ("XA2p", "XA2n", 1, "MY"),
                             ("XD2p", "XD2n", 0, "MX")):
        assert F.box(a)[axis] == F.box(b)[axis]
        assert (F.PLACE[a][2], F.PLACE[b][2]) == ("R0", turn)


@pytest.mark.parametrize("orient", ["R0", "MX", "MY", "R180"])
def test_orientation_keeps_the_box(orient):
    assert F.transform(orient, (3, 5), (10, 20))(0, 0) == {
        "R0": (3, 5), "MX": (3, 25), "MY": (13, 5), "R180": (13, 25)}[orient]


def test_placement_is_drc_clean():
    gds, cell = F.generate()
    r = subprocess.run([os.path.join(REPO, "scripts", "drc_block.sh"), gds, cell],
                       capture_output=True, text=True, timeout=1800)
    assert r.returncode == 0, r.stdout[-3000:]
