# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""MOS capacitor arrays (Plan 2 Task 12): the supply decap cells and refs' cap banks.

    gds, cell = generate(20)           # cell "decap_20": vdd (gate) to vss, 20 pF at 3.0 V

The array is a lay.Block of square nfet_03v3 units with all gates on one net, inside a
substrate ring."""
import os

from lay import IMP_TAP, PITCH, RING, RING_GAP, Block, Layout, snap
from momcap import OUT

UNIT = 10000                           # gate W = L, nm
DENSITY = 3.8                          # fF/um^2 at 3.0 V: 3.82 at ss 125 C, 4.0 typical
ROWS = 5
EDGE = RING + RING_GAP + IMP_TAP       # array box to the outside of its ring


def array(gate, sd, rows, cols, bar="t"):
    return Block([["C"] * cols] * rows, {"C": (sd, gate, sd, UNIT, UNIT)}, bars={gate: bar},
                 dummies=False)


def _cols(c_pf):
    return -(-c_pf * 1000 // (DENSITY * (UNIT / 1000) ** 2 * ROWS))


def netlist(c_pf):
    m = int(ROWS * _cols(c_pf))
    return (f".subckt decap_{c_pf:g} vdd vss\n"
            f"XC vss vdd vss vss nfet_03v3 w={UNIT // 1000}u l={UNIT // 1000}u m={m}\n"
            f".ends decap_{c_pf:g}\n")


def generate(c_pf):
    """Write the GDS; returns (path, cell). vdd and vss each get several Metal3 trunks."""
    cell = f"decap_{c_pf:g}"
    lay = Layout(cell)
    b = array("vdd", "vss", ROWS, int(_cols(c_pf)))
    ring, (xl, _) = lay.ring("n", (0, b.lo, b.w, b.hi), None)
    trunk = {"vss": snap(b.w / 2) - 2 * PITCH, "vdd": snap(b.w / 2) + 2 * PITCH}
    taps = b.draw(lay, 0, 0, trunk)
    for net, x in trunk.items():
        ys = taps[net] + ([ring[1] + IMP_TAP + RING // 2] if net == "vss" else [])
        if net == "vss":
            lay.stack("m1", "m3", x, ys[-1])
        lay.vwire("m3", x, min(ys), ring[3])
        lay.label(net, "m3", x, ring[3])
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, f"{cell}.gds")
    lay.write(path)
    return path, cell


if __name__ == "__main__":
    print(generate(20))
