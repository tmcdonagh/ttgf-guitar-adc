# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""Layout of cmp (Plan 2 Task 12): the StrongARM comparator of analog/blocks/comparator.py.

Every pair (input, cross-coupled, reset, inverters, NOR halves) is drawn as one mirrored block,
so the op / on sides see the same devices and nearly the same wiring. "name~" = drain and
source swapped, which lets neighbours share a diffusion."""
import os

import comparator
from lay import Block, Layout, band, snap
from momcap import OUT

ROWS = {   # block -> (devices, columns after which the diffusion is cut, gate bars)
    "tail": (["MT"], [], {"clk": "b"}),
    "pair": (["M1~", "M2~"], [], {"inp": "b", "inn": "t"}),
    "xn": (["M3", "M4"], [0], {"on": "b", "op": "t"}),
    "invn": (["MISn~", "MIRn~"], [], {"op": "b", "on": "t"}),
    "norqn": (["MNQa", "MNQb"], [], {"r": "b", "qb": "t"}),
    "norbn": (["MNBa", "MNBb"], [], {"s": "b", "q": "t"}),
    "rst": (["MR2~", "MR0~", "MR1~", "MR3~"], [1], {"clk": "b"}),
    "xp": (["M5~", "M6~"], [], {"on": "b", "op": "t"}),
    "invp": (["MISp~", "MIRp~"], [], {"op": "b", "on": "t"}),
    "norqp": (["MNQp1", "MNQp2~"], [], {"r": "b", "qb": "t"}),
    "norbp": (["MNBp1", "MNBp2~"], [], {"s": "b", "q": "t"}),
}
NMOS = ("tail", "pair", "xn", "invn", "norqn", "norbn")
# Metal4, bottom to top; None = an empty lane. dp / dn and op / on each see the same quiet
# neighbours: with the clock next to dp the extracted offset was 12-14 mV.
BUSES = ("clk", "vss", None, "dp", "t", "dn", None, "op", "on", None, "vdd", "s", "r", "q", "qb")
# Metal3 trunks, left to right: mirrored about the block centre
TRUNKS = {"pair": ("dp", "inp", "t", "inn", "dn"), "xn": ("dp", "op", "on", "dn"),
          "invn": ("s", "op", "vss", "on", "r"), "invp": ("s", "op", "vdd", "on", "r"),
          "rst": ("dp", "op", "vdd", "clk", "on", "dn"), "xp": ("op", "vdd", "on")}


def generate():
    """Write the GDS; returns (path, "cmp")."""
    dev = {n: (d, g, s, snap(w * 1e3), snap(l * 1e3))
           for n, d, g, s, _, _, w, l in comparator._devices(comparator.DEFAULTS)}
    blocks = {k: Block([r], dev, cut, bars, dummies=False) for k, (r, cut, bars) in ROWS.items()}
    for k, order in TRUNKS.items():
        assert set(order) == set(blocks[k].nets)
        blocks[k].nets = list(order)
    lay = Layout(comparator.NAME)
    band(lay, [("vss", "n", NMOS, 400), ("vdd", "p", [k for k in ROWS if k not in NMOS], 0)],
         blocks, BUSES, {"inp": ("pair", "bottom"), "inn": ("pair", "bottom"),
                         "clk": ("tail", "bottom"), "q": ("norbp", "top"), "qb": ("norqp", "top")},
         ("vss", "vdd"))
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, f"{comparator.NAME}.gds")
    lay.write(path)
    return path, comparator.NAME


if __name__ == "__main__":
    print(generate())
