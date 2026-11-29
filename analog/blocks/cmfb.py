# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""Switched-capacitor CMFB (Plan 2 Task 6), Castello type, one per OTA.

    from cmfb import netlist, PORTS
    txt = netlist(200, 100)    # ".subckt sc_cmfb outp outn vcm vbias_ref ctl phi1 phi2 phi1b phi2b vdd vss"

Port order (fixed, ruling R13): outp outn vcm vbias_ref ctl phi1 phi2 phi1b phi2b vdd vss
(the plan's seven ports first, then four extra ones: CMOS switches are needed because the
outputs swing 0.7-2.3 V and ctl/vbias_ref sit near VDD - 1 V).
- phi1/phi2 and phi1b/phi2b MUST come from the Task 7 clock generator (clkgen p1/p2 and
  their complements p1b/p2b), so each TG's two gates switch together.
- vbias_ref MUST be tied to the served OTA's `ibias` node (ota_fc port), the gate of the
  fixed top-source units: that is the balance point of cmfb_ctl.
- vdd/vss: the TG bulks (VDPWR/VGND).

    Cc_p: outp - ctl, Cc_n: outn - ctl              (c_cm_ff each, always connected)
    phi1: Cs_p across Cc_p, Cs_n across Cc_n         (charge sharing: outputs <-> ctl)
    phi2: Cs_p, Cs_n refreshed to (vcm, vbias_ref)  (c_s_ff each)

Steady state: Cc holds vcm - vbias_ref, so the output CM sits at vcm when ctl sits at
vbias_ref. With ota_fc, vbias_ref is the OTA's `ibias` node (the gate of the fixed half of
its top sources), so the balance point is cmfb_ctl ~ ibias. Each phi1 removes Cs/(Cs + Cc)
= 1/3 of a CM error (first order, monotonic). Connect the loop's phi1 (sample) to phi1: the
charge sharing then disturbs OTA1's output in the sample phase, and in phi2 (integrate) the
outputs see only Cc. The vcm and vbias_ref inputs are capacitive: in steady state Cs is
refreshed to the voltage it already holds, so they carry no DC current.

Caps are ideal here (MOM in Task 10). Switches: near-minimum transmission gates (TG dict;
Ron <~ 10 kohm, Ron x Cs ~ 1 ns), bulks on vss/vdd. Their channel charge sets the CM error:
each refresh leaves ~(q_a - q_b) / 2 on Cs (a side at ~VCM, b side at ~VDD - 1 V, where the
PMOS carries most of the charge), i.e. ~q / Cs of CM offset. With 1/0.28 + 2/0.28 um
switches that was -16 mV; the b-side PMOS at 0.3 um balances the two sides (|CM error|
<= ~5 mV for OTA1 and OTA2 over corners and VDD 3.0-3.6 V).
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import specs  # noqa: E402

NAME = "sc_cmfb"
PORTS = ("outp", "outn", "vcm", "vbias_ref", "ctl", "phi1", "phi2", "phi1b", "phi2b",
         "vdd", "vss")
TG = dict(l=0.28,                     # all switch devices, um
          wn_a=0.5, wp_a=0.5,         # a side (outp/outn and vcm, ~VCM)
          wn_b=0.5, wp_b=0.3)         # b side (ctl and vbias_ref, ~VDD - 1 V)

# MOM area model of docs/analog-arch.md (f) (study MOM density x 1.3 for spacing/shield)
MOM_FF_PER_UM2 = 0.5
MOM_FACTOR = 1.3
TG_UM2 = 25.0           # one TG incl. contacts and its share of the tap ring


def _tg(name, a, b, ph, phb, side):
    n, p, l = TG[f"wn_{side}"], TG[f"wp_{side}"], TG["l"]
    return [f"{name}n {a} {ph} {b} vss nfet_03v3 w={n}u l={l}u",
            f"{name}p {a} {phb} {b} vdd pfet_03v3 w={p}u l={l}u"]


def netlist(c_cm_ff: float, c_s_ff: float) -> str:
    """`.subckt sc_cmfb` (PORTS) with Cc = c_cm_ff and Cs = c_s_ff per side."""
    if c_cm_ff <= 0 or c_s_ff <= 0:
        raise ValueError("caps must be > 0")
    L = [f".subckt {NAME} " + " ".join(PORTS),
         f"CCp outp ctl {c_cm_ff}f", f"CCn outn ctl {c_cm_ff}f",
         f"CSp ap bp {c_s_ff}f", f"CSn an bn {c_s_ff}f",
         "* phi1: share with the outputs / ctl",
         *_tg("XS1a", "ap", "outp", "phi1", "phi1b", "a"),
         *_tg("XS1b", "bp", "ctl", "phi1", "phi1b", "b"),
         *_tg("XS1c", "an", "outn", "phi1", "phi1b", "a"),
         *_tg("XS1d", "bn", "ctl", "phi1", "phi1b", "b"),
         "* phi2: refresh to vcm / vbias_ref",
         *_tg("XS2a", "ap", "vcm", "phi2", "phi2b", "a"),
         *_tg("XS2b", "bp", "vbias_ref", "phi2", "phi2b", "b"),
         *_tg("XS2c", "an", "vcm", "phi2", "phi2b", "a"),
         *_tg("XS2d", "bn", "vbias_ref", "phi2", "phi2b", "b"),
         f".ends {NAME}"]
    return "\n".join(L) + "\n"


def area_um2(c_cm_ff: float, c_s_ff: float) -> float:
    """One CMFB: 2 x (Cc + Cs) of MOM at MOM_FF_PER_UM2 x MOM_FACTOR plus 8 TGs."""
    return 2 * (c_cm_ff + c_s_ff) / MOM_FF_PER_UM2 * MOM_FACTOR + 8 * TG_UM2


def area_both_um2() -> float:
    """OTA1's CMFB (cmfb.cc_ff / cs_ff) plus OTA2's (x ota2.scale): cmfb.area_um2_max."""
    s = specs.load()
    k = s["ota2.scale"]
    return (area_um2(s["cmfb.cc_ff"], s["cmfb.cs_ff"])
            + area_um2(k * s["cmfb.cc_ff"], k * s["cmfb.cs_ff"]))
