# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""CMOS inverter smoke test of the harness: switching threshold and delay per corner.

    .venv/bin/python analog/sim/smoke_inv.py   -> analog/results/smoke_inv.txt
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from spice import CORNERS, sweep

INV = """\
Vdd vdd 0 {vdd}
Vin in 0 {vin}
Xn out in 0 0 nfet_03v3 w=1u l=0.28u
Xp out in vdd vdd pfet_03v3 w=2u l=0.28u
Cl out 0 20f
"""


def dc_netlist(corner, temp, vdd):
    return (INV.format(vdd="{vdd}", vin="0") + ".dc Vin 0 {vdd} 0.01\n.save v(in) v(out)\n")


def tran_netlist(corner, temp, vdd):
    return (INV.format(vdd="{vdd}", vin="pulse(0 {vdd} 1n 100p 100p 5n 10n)")
            + ".tran 10p 4n\n.save v(in) v(out)\n")


def threshold(d, vdd):
    """Vin where Vout = Vin (linear interpolation)."""
    f = d["v(out)"] - d["v(in)"]
    i = int(np.argmax(f < 0))
    x0, x1, y0, y1 = d["v(in)"][i - 1], d["v(in)"][i], f[i - 1], f[i]
    return float(x0 + (x1 - x0) * y0 / (y0 - y1))


def delay(d, vdd):
    """Input rising 50% -> output falling 50%."""
    t, vi, vo = d["time"], d["v(in)"], d["v(out)"]

    def cross(v, lvl, falling):
        s = (v < lvl) if falling else (v > lvl)
        i = int(np.argmax(s & (t > 0)))
        return float(t[i - 1] + (t[i] - t[i - 1]) * (lvl - v[i - 1]) / (v[i] - v[i - 1]))
    return cross(vo, vdd / 2, True) - cross(vi, vdd / 2, False)


def measure_all(vdd=3.3, temp=27):
    """{corner: (threshold_V, delay_s)}"""
    dc = {c: d for c, _, _, d in sweep(dc_netlist, CORNERS, (temp,), (vdd,))}
    tr = {c: d for c, _, _, d in sweep(tran_netlist, CORNERS, (temp,), (vdd,))}
    return {c: (threshold(dc[c], vdd), delay(tr[c], vdd)) for c in CORNERS}


if __name__ == "__main__":
    res = measure_all()
    out = os.path.join(os.path.dirname(__file__), "..", "results", "smoke_inv.txt")
    lines = ["# CMOS inverter nfet_03v3 1/0.28, pfet_03v3 2/0.28, 20 fF load, VDD=3.3 V, 27 C",
             "# corner  Vth_switch[V]  tpHL[ps]"]
    lines += [f"{c:8s} {vth:.4f} {tpd*1e12:8.1f}" for c, (vth, tpd) in res.items()]
    open(out, "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))
