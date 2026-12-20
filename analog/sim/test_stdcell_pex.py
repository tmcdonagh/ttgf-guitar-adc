# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""The extracted standard cells agree with the foundry's Liberty timing."""
import os
import re
import sys

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "blocks"), os.path.dirname(HERE)]
import clockgen  # noqa: E402
import specs  # noqa: E402
from spice import run  # noqa: E402

POINTS = (("tt_025C_3v30", "typical", 25, 3.3), ("ss_125C_3v00", "ss", 125, 3.0),
          ("ff_n40C_3v60", "ff", -40, 3.6))
SLEW, LOAD = 0.2, 0.02                             # ns, pF


def liberty(cell, lib):
    """[rise, fall] delay [ns] at SLEW / LOAD (first timing arc)."""
    path = clockgen.STD_CELL_LEF.replace("/lef/", "/lib/").replace(".lef", f"__{lib}.lib")
    txt = open(path).read()
    txt = txt[re.search(rf'cell ?\("?{clockgen.PREFIX}{cell}"?\)', txt).start():]
    out = []
    for k in ("cell_rise", "cell_fall"):
        m = re.search(k + r'.*?index_1 ?\("([^"]*)"\);\s*index_2 ?\("([^"]*)"\);\s*'
                      r"values ?\((.*?)\);", txt, re.S)
        slew, load = ([float(x) for x in m[i].split(",")] for i in (1, 2))
        rows = [[float(x) for x in r.split(",")] for r in re.findall(r'"([^"]*)"', m[3])]
        out.append(float(np.interp(SLEW, slew, [np.interp(LOAD, load, r) for r in rows])))
    return out


def simulated(cell, corner, temp, vdd):
    d = run(clockgen.INCLUDE + "\nVd vdd 0 {vdd}\nVs vss 0 0\n"
            f"Vi i 0 pulse(0 {{vdd}} 5n {SLEW}n {SLEW}n 30n 80n)\n"
            + clockgen.cell("X1", cell, "i", "z") + f"\nCl z 0 {LOAD}p\n"
            ".tran 10p 70n\n.save v(z)\n", corner=corner, temp=temp, vdd=vdd)
    t, e = d["time"], d["v(z)"] - vdd / 2
    k = [i for i in np.nonzero(np.diff(np.sign(e)))[0] if t[i] > 4e-9]
    x = [t[i] - e[i] * (t[i + 1] - t[i]) / (e[i + 1] - e[i]) for i in k]
    return [(x[0] - 5e-9) * 1e9 - SLEW / 2, (x[1] - 35e-9) * 1e9 - SLEW * 1.5]


@pytest.mark.parametrize("cell", sorted({*clockgen.CHAIN_NO, *clockgen.CHAIN_ADV, "buf_2"}))
def test_delay_matches_liberty(cell):
    tol = specs.load()["clockgen.cell_delay_tol_pct"] / 100
    for lib, corner, temp, vdd in POINTS:
        assert simulated(cell, corner, temp, vdd) == pytest.approx(liberty(cell, lib), rel=tol), \
            (cell, corner)
