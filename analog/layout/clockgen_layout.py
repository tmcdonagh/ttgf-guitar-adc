# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""Layout of clkgen and dacsel (Plan 2 Task 12): standard cells in rows, see stdcells.py.

clkgen: two rows per phase. Each holds the driver group of one output pair; the early row also
has the NOR gate and the first non-overlap delay, the delayed row the rest of the chain. Phase
2 is stacked on phase 1 in the same order."""
import functools
import os

import clockgen
import switches
from lay import Layout
from momcap import OUT
from stdcells import reference, route, tied

DRIVERS = ["Xbuf{}", "Xpre{}", "Xdp{}", "Xdn{}"]


def _group(k):
    return [c.format(k) for c in DRIVERS]


ROWS = {
    "clkgen": [["Xia", "Xib", "Xn1", "Xno10", *_group("1")],
               ["Xcc", "Xno11", "Xad10", "Xad11", *_group("1d")],
               ["Xn2", "Xno21", "Xad20", "Xad21", *_group("2d")],
               ["Xno20", *_group("2")]],
    clockgen.ANTENNA: [["Xa", "Xb"]],
    "dacsel": [["Xnp", "Xbf", "Xip"], ["Xif", "Xnn", "Xin"]],
}


def _source(name):
    txt = clockgen.netlist() if name == "clkgen" else \
        clockgen.antenna_netlist() if name == clockgen.ANTENNA else \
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
          txt.split("\n")[0].split()[2:])
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, f"{name}.gds")
    lay.write(path)
    return path, name


if __name__ == "__main__":
    print(generate("clkgen"), generate("dacsel"))
