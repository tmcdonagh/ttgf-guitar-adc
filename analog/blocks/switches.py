# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""Loop switches (Plan 2 Task 7): the transmission gate and the DAC select logic.

    from switches import netlist
    txt = netlist()     # ".subckt tg a b en enb vdd vss" and ".subckt dacsel ..."

tg (ports a b en enb vdd vss): nfet_03v3 (gate en, bulk vss) || pfet_03v3 (gate enb, bulk
vdd), 3.3 V devices. The brief's ports are a b en enb; vdd / vss are appended because the
bulks need them, as cmfb.py's switches do (ruling R13). Size TG = 4 / 8 um at L 0.28 um.
The worst Ron over 0.3-3.0 V at VDD 3.0 V is ~1.4 kohm (ss 125 C, near 2 V). That is
below the 1714 ohm = switches.rc_ns_max / (Cs + Cdac) that the OTA1 settling test assumes.
Drive en / enb from a clkgen phase and its complement (p1 / p1b, ...).

dacsel (ports fb ph selp selpb seln selnb vdd vss): gf180mcu 7-track std cells (include
clockgen.INCLUDE once per deck). It gates the phi2 DAC switches by the bit:
    selp = ph AND fb       selpb = NOT selp      (VREFP-side TGs: en = selp, enb = selpb)
    seln = ph AND NOT fb   selnb = NOT seln      (VREFN-side TGs)
fb is buffered (fbi) and inverted (fbb) first. Those two nets are what test_fb_lead
checks as settled before ph rises. Connect ph = p2d, the delayed phase, because the DAC
switches sit on the Cdac bottom plate (input side). fb = codec_core adc_fb
(1 = +full-scale). Each sel output drives about 4 TGs: Cdac1 p/n and Cdac2 p/n of the
selected polarity.
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import clockgen  # noqa: E402

TG_PORTS = ("a", "b", "en", "enb", "vdd", "vss")
DACSEL_PORTS = ("fb", "ph", "selp", "selpb", "seln", "selnb", "vdd", "vss")
TG = dict(wn=4.0, wp=8.0, l=0.28)          # um

# fb -> fbi / fbb, then NAND2 + inverter per side; drive cells sized for ~4 TGs + wiring
DACSEL_CELLS = (("Xbf", "buf_2", ("fb", "fbi")),
                ("Xif", "inv_2", ("fb", "fbb")),
                ("Xnp", "nand2_2", ("ph", "fbi", "selpb")),
                ("Xnn", "nand2_2", ("ph", "fbb", "selnb")),
                ("Xip", "clkinv_4", ("selpb", "selp")),
                ("Xin", "clkinv_4", ("selnb", "seln")))

# Area model: one TG of TG size incl. contacts and its share of the tap ring, and the
# number of loop TGs (docs/analog-arch.md: ~40, incl. int1/int2 per side and resets).
TG_UM2 = 32.0
N_TG = 40
GUARD_RING_UM2 = 400.0


def netlist() -> str:
    """`.subckt tg` and `.subckt dacsel`."""
    n, p, l = TG["wn"], TG["wp"], TG["l"]
    L = [".subckt tg " + " ".join(TG_PORTS),
         f"XN a en b vss nfet_03v3 w={n}u l={l}u",
         f"XP a enb b vdd pfet_03v3 w={p}u l={l}u",
         ".ends tg",
         ".subckt dacsel " + " ".join(DACSEL_PORTS)]
    L += [clockgen.cell(name, c, *pins) for name, c, pins in DACSEL_CELLS]
    L.append(".ends dacsel")
    return "\n".join(L) + "\n"


def area_um2() -> float:
    """N_TG TGs + the dacsel cells (LEF area / clockgen.UTILIZATION) + guard ring."""
    cells = sum(clockgen.cell_area_um2(c) for _, c, _ in DACSEL_CELLS)
    return N_TG * TG_UM2 + cells / clockgen.UTILIZATION + GUARD_RING_UM2
