# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""Layout of `infilt`, the RC filter between ua[0] and the guitar buffer (blocks/inbuf.py).

    gds, cell = generate()

One row of native NMOS capacitors in a substrate ring, the poly resistor strips to its right.
Pins on Metal3 only: the macro's Metal4 supply rails pass over the cell."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [p for p in (HERE, os.path.join(os.path.dirname(HERE), "blocks"))
                if p not in sys.path]
import inbuf  # noqa: E402
from lay import BAR, IMP_TAP, PITCH, RING, Block, Layout, snap  # noqa: E402
from momcap import OUT  # noqa: E402
from resistor import size, string  # noqa: E402

KIND, GAP = "ppolyf_u_1k", 900         # GAP: ring to resistor (its marker reaches 0.4 um)


def netlist():
    return inbuf.filter_netlist()


def generate():
    """Write the GDS; returns (path, cell)."""
    p = {k: round(v * 1e3) if k in ("r_w", "r_l", "c_w", "c_l") else v
         for k, v in inbuf.FILTER.items()}
    assert p["r_n"] % 2 == 0, "both ends of the resistor must be at the bottom"
    lay = Layout(inbuf.FLT)
    b = Block([["C"] * p["c_m"]], {"C": ("vss", "out", "vss", p["c_w"], p["c_l"])},
              bars={"out": "b"}, dummies=False, native=True)
    ring, (_, xr) = lay.ring("nat", (0, b.lo, b.w, b.hi), None)
    trunk = {"vss": snap(b.w / 2) - 2 * PITCH, "out": snap(b.w / 2) + 2 * PITCH}
    taps = b.draw(lay, 0, 0, trunk)
    foot = ring[1] + IMP_TAP + RING // 2
    lay.stack("m1", "m3", trunk["vss"], foot)
    lay.vwire("m3", trunk["vss"], foot, ring[3])
    lay.label("vss", "m3", trunk["vss"], ring[3])
    # resistor: strips centred on the ring's height
    x0 = ring[2] + GAP
    y0 = snap((ring[1] + ring[3] - size(KIND, p["r_n"], p["r_w"], p["r_l"])[1]) / 2)
    nodes = string(lay, KIND, x0, y0, p["r_n"], p["r_w"], p["r_l"])
    (xa, ya), (xb, yb) = nodes[-1], nodes[0]          # the far strip's end is the pad side
    lay.stack("m1", "m3", xa, ya)
    lay.label("in", "m3", xa, ya)
    y = taps["out"][0]
    assert y == -BAR
    lay.stack("m1", "m2", xb, yb)
    lay.vwire("m2", xb, y, yb)
    lay.hwire("m2", trunk["out"], xb, y)
    lay.label("out", "m3", trunk["out"], y)
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, f"{inbuf.FLT}.gds")
    lay.write(path)
    return path, inbuf.FLT


if __name__ == "__main__":
    print(generate())
