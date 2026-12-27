# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""Standard cells with their internal wiring (Plan 2 Task 12).

    .venv/bin/python analog/sim/stdcell_pex.py        -> analog/blocks/stdcells_pex.spice

The SPICE netlists that ship with gf180mcu_fd_sc_mcu7t5v0 are bare transistors. Against the
foundry's Liberty timing the delay cells come out up to 2 x too fast; the same cells with the
capacitances Magic extracts from the PDK's GDS agree within 10 % (test_stdcell_pex.py). So
the blocks simulate with the extracted ones; LVS keeps the bare ones."""
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ANALOG = os.path.dirname(HERE)
sys.path[:0] = [HERE, os.path.join(ANALOG, "blocks")]
import clockgen  # noqa: E402

CELLS = ("buf_2", "buf_8", "inv_2", "inv_8", "clkinv_4", "clkinv_8", "clkinv_16", "nor2_1", "nand2_2",
         "dlya_1", "dlyb_1", "dlyc_1", "dlyd_1", "dffq_1", "antenna")
GDS = clockgen.STD_CELL_LEF.replace("/lef/", "/gds/").replace(".lef", ".gds")


def extract(cell):
    """One cell's extracted `.subckt`, ports in the order of the PDK's netlist."""
    name = clockgen.PREFIX + cell
    r = subprocess.run([os.path.join(ANALOG, "..", "scripts", "pex_block.sh"), GDS, name],
                       capture_output=True, text=True, env={**os.environ, "PEX_R": "0"})
    if r.returncode:
        raise RuntimeError(r.stdout + r.stderr)
    with open(r.stdout.strip()) as f:
        txt = re.sub(r"\n\+", " ", f.read())
    with open(clockgen.STD_CELL_SPICE) as f:
        want = re.search(rf"(?im)^\.subckt {name} (.*)$", f.read())[1].split()
    head = re.search(rf"^\.subckt {name} (.*)$", txt, re.M)
    if sorted(want) != sorted(head[1].split()):
        raise RuntimeError(f"{name}: ports {head[1]} are not {want}")
    body = txt[head.end():txt.index(".ends", head.end())]
    return f".subckt {name} {' '.join(want)}{body}.ends\n"


if __name__ == "__main__":
    with open(clockgen.STD_CELL_PEX, "w") as out:
        out.write("* SPDX-FileCopyrightText: © 2022 GlobalFoundries PDK Authors\n"
                  "* SPDX-License-Identifier: Apache-2.0\n"
                  "* Extracted from the gf180mcu_fd_sc_mcu7t5v0 GDS by analog/sim/stdcell_pex.py"
                  " (Magic, C only). Do not edit.\n")
        out.writelines(extract(c) for c in CELLS)
