# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""Layout of clkgen and dacsel (Plan 2 Task 12): standard cells in rows, see stdcells.py.

clkgen: one row per output pair (its drivers, the cross-coupled pair, the advance delay of a
delayed phase), the gates and the other delays in the middle row between phase 1 and phase 2."""
import functools
import os

import clockgen
import switches
from lay import Layout
from momcap import OUT
from stdcells import reference, route, tied

DRIVERS = ["Xbuf{}", "Xpre{}", "Xdp{}", "Xka{}", "Xkb{}", "Xdn{}"]


def _group(k):
    return [c.format(k) for c in DRIVERS]


ROWS = {
    # Xia sits outside the middle row: in an inv_2 the output leaves up and the input down, so two
    # in series cannot share a row
    "clkgen": [_group("1"), ["Xia", "Xad10", "Xad11", *_group("1d")],
               ["Xno10", "Xno11", "Xno12", "Xcc", "Xip", "Xin0", "Xin1", "Xib", "Xn1", "Xn2",
                "Xno22", "Xno21", "Xno20"],
               ["Xad20", "Xad21", *_group("2d")], _group("2")],
    clockgen.ANTENNA: [["Xa", "Xb"]],
    clockgen.CHOPGEN: [["Xba", "Xff"], ["Xia", "Xiq", "Xbb", "Xnb", "Xna", "Xib"]],
    "dacsel": [["Xnp", "Xbf", "Xip"], ["Xif", "Xnn", "Xin"]],
}


MARGIN = {clockgen.CHOPGEN: 2640}       # few cells, many nets: lanes outside the rows too


def _source(name):
    txt = clockgen.netlist() if name == "clkgen" else \
        clockgen.antenna_netlist() if name == clockgen.ANTENNA else \
        clockgen.chopgen_netlist() if name == clockgen.CHOPGEN else \
        switches.netlist()[switches.netlist().index(".subckt dacsel"):]
    return txt, {ln.split()[0]: ln for ln in txt.splitlines() if ln.startswith("X")}


def netlist(name):
    """LVS reference: the block and the standard cells' own subcircuits."""
    return reference(_source(name)[0])


@functools.cache
def generate(name):
    """Write the GDS; returns (path, name)."""
    txt, inst = _source(name)
    assert sorted(i for r in ROWS[name] for i in r) == sorted(inst)
    lay = Layout(name)
    route(lay, [tied([inst[i] for i in r]) for r in ROWS[name]],
          txt.split("\n")[0].split()[2:], MARGIN.get(name, 0))
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, f"{name}.gds")
    lay.write(path)
    return path, name


if __name__ == "__main__":
    print(generate("clkgen"), generate("dacsel"))
