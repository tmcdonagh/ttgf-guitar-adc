# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""Probe buffer (Plan 2 Task 9): subckt `probebuf`, OTA1 output (one side) -> ua[3].

    from probebuf import netlist, PORTS
    txt = netlist()        # ".subckt probebuf vdd vss in out en ibias"

Ports (fixed, the brief's): vdd vss in out en ibias
- `in`    : OTA1 output x1p (one side). It sees only an input-isolation TG (XTN / XTP, en),
            so with en = 0 it is loaded by the TG's off-state drain cap only
            (probebuf.cin_off_ff_max); with en = 1 by the TG + the native gate
            (probebuf.cin_on_ff_max).
- `out`   : ua[3]: the pad (probebuf.load_pf) and the demo board's 10 kohm pull-down
            (probebuf.load_kohm, which is real and stays on). en = 0: high-Z (both output
            devices off), so the pull-down takes ua[3] to 0 V.
- `en`    : ui[6]. 1 = probe on.
- `ibias` : bias.netlist() `ibn_probebuf` (300 uA NMOS sink) into the PMOS diode XPD through
            the series switch XSB (bias.py: "the consumer gates it with a series switch").

Circuit: a unity follower over probebuf.vout_min_v..vout_max_v (0.8-2.4 V at VDD 3.0 V):
- a small native NMOS pair (nfet_06v0_nvt, W/L 1/8: a few fF of gate, bootstrapped by the
  follower) on a 4 uA tail: 0.8-2.4 V needs neither the PMOS pair nor the low-VDSAT folding
  of inbuf (the folding nodes sit ~0.2 V below VDD, vcp diode);
- a folded cascode with the current mirror at the TOP (PMOS, self-biased on x1) and fixed
  NMOS sinks at the bottom, so the single-ended output x2 sits near VDD - VSG and drives a
  PMOS output device directly;
- the output: PMOS driver XPO (gate x2) sources whatever the 10 kohm pull-down needs (240 uA
  at 2.4 V) plus a 30 uA NMOS sink. (A class-A PMOS current source with an NMOS driver,
  the first draft, could not reach 2.4 V at the low-bias corners: 300 uA - 38 % into
  10 kohm is 1.9 V.) Ahuja compensation: Cc from out into the NMOS cascode source f2n.
Supply while on: 300 uA in XPD (the bias sink's own current) + the load current + ~50 uA
(probebuf.txt); 0 when off (the bias sink is opened by XSB).
Measured: analog/results/probebuf.txt (test_probebuf.py).
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)              # cmfb / inbuf (area models)

NAME = "probebuf"
PORTS = ("vdd", "vss", "in", "out", "en", "ibias")
DIFF_UM = 0.36


DEFAULTS = dict(
    n_d=30,                      # XPD diode units on ibias (10 uA each: bias.i_probebuf_ua)
    w_pu=4.84, l_pu=0.5,         # PMOS unit (10 uA at gm/ID 8)
    w_nu=2.66, l_nu=1.0,         # NMOS unit (10 uA at gm/ID 8)
    n_s=1,                       # bottom sink per side (NMOS units, fixed bias)
    n_os=3,                      # output NMOS sink (NMOS units, 30 uA)
    w_nt=1.06,                   # native-pair tail NMOS width (l_nu): 0.4 unit = 4 uA
    w_nat=1.0, l_nat=8.0,        # native input pair, each
    w_pf=4.84, l_pf=0.5,         # top PMOS mirror (self-biased on x1), each
    w_pc=10.0, l_pc=0.5,         # PMOS cascodes
    w_nc=3.0, l_nc=0.5,          # NMOS cascodes
    w_po=100.0, l_po=0.5,        # output PMOS driver (gate x2)
    nf_po=1,                     # its fingers (same total W); the layout draws 5
    w_vcp=1.5, l_vcp=0.5,        # vcp diode (f1p / f2p ~ VDD - 0.2 V)
    w_vcn=0.6, l_vcn=1.5,        # vcn diode
    w_tn=0.5, w_tp=1.0, l_t=0.28,  # input isolation TG
    cc_ff=500.0,                 # Ahuja compensation cap out -> f2n (MOM)
)


def _geo(w):
    a = w * DIFF_UM
    return f"ad={a:.4g}p as={a:.4g}p pd={w + 2 * DIFF_UM:.4g}u ps={w + 2 * DIFF_UM:.4g}u"


def _m(name, d, g, s, b, typ, w, l, m=1):
    return f"{name} {d} {g} {s} {b} {typ} w={w:.4g}u l={l:.4g}u m={int(m)} {_geo(w)}"


def sizes(**params) -> dict:
    unknown = set(params) - set(DEFAULTS)
    if unknown:
        raise TypeError(f"unknown probebuf params {sorted(unknown)}")
    return {**DEFAULTS, **params}


def netlist(**params) -> str:
    """`.subckt probebuf vdd vss in out en ibias` (PORTS)."""
    p = sizes(**params)
    P, N, NAT = "pfet_03v3", "nfet_03v3", "nfet_06v0_nvt"
    wp, lp, wn, ln = p["w_pu"], p["l_pu"], p["w_nu"], p["l_nu"]
    L = [f".subckt {NAME} " + " ".join(PORTS),
         "* enable: enb inverter, input isolation TG, bias series switch, off-state clamps",
         _m("XIEP", "enb", "en", "vdd", "vdd", P, 2, 0.28),
         _m("XIEN", "enb", "en", "vss", "vss", N, 1, 0.28),
         _m("XTN", "g", "en", "in", "vss", N, p["w_tn"], p["l_t"]),
         _m("XTP", "g", "enb", "in", "vdd", P, p["w_tp"], p["l_t"]),
         _m("XGD", "g", "enb", "vss", "vss", N, 0.5, 0.28),
         _m("XSB", "pb", "enb", "ibias", "vdd", P, 20, 0.28),
         _m("XSU", "pb", "en", "vdd", "vdd", P, 2, 0.28),
         _m("XSX1", "x1", "en", "vdd", "vdd", P, 2, 0.28),
         _m("XSX2", "x2", "en", "vdd", "vdd", P, 2, 0.28),
         _m("XSN", "vbn", "enb", "vss", "vss", N, 2, 0.28),
         "* bias: PMOS diode on ibias, legs",
         _m("XPD", "pb", "pb", "vdd", "vdd", P, wp, lp, p["n_d"]),
         _m("XPL1", "vbn", "pb", "vdd", "vdd", P, wp, lp),
         _m("XNB", "vbn", "vbn", "vss", "vss", N, wn, ln),
         _m("XPL2", "vcn", "pb", "vdd", "vdd", P, wp, lp),
         _m("XNVC", "vcn", "vcn", "vss", "vss", N, p["w_vcn"], p["l_vcn"]),
         _m("XNL3", "vcp", "vbn", "vss", "vss", N, wn, ln),
         _m("XPVC", "vcp", "vcp", "vdd", "vdd", P, p["w_vcp"], p["l_vcp"]),
         "* native input pair (gate out / g), NMOS tail",
         _m("XN1", "f1p", "out", "tn", "vss", NAT, p["w_nat"], p["l_nat"]),
         _m("XN2", "f2p", "g", "tn", "vss", NAT, p["w_nat"], p["l_nat"]),
         _m("XNT", "tn", "vbn", "vss", "vss", N, p["w_nt"], ln),
         "* top PMOS mirror (diode side x1) + cascodes, bottom fixed sinks + cascodes",
         _m("XPF1", "f1p", "x1", "vdd", "vdd", P, p["w_pf"], p["l_pf"]),
         _m("XPF2", "f2p", "x1", "vdd", "vdd", P, p["w_pf"], p["l_pf"]),
         _m("XPC1", "x1", "vcp", "f1p", "vdd", P, p["w_pc"], p["l_pc"]),
         _m("XPC2", "x2", "vcp", "f2p", "vdd", P, p["w_pc"], p["l_pc"]),
         _m("XNC1", "x1", "vcn", "f1n", "vss", N, p["w_nc"], p["l_nc"]),
         _m("XNC2", "x2", "vcn", "f2n", "vss", N, p["w_nc"], p["l_nc"]),
         _m("XNS1", "f1n", "vbn", "vss", "vss", N, wn, ln, p["n_s"]),
         _m("XNS2", "f2n", "vbn", "vss", "vss", N, wn, ln, p["n_s"]),
         "* output: PMOS driver on x2, NMOS sink (the 10 kohm pull-down takes the rest)",
         _m("XPO", "out", "x2", "vdd", "vdd", P, p["w_po"] / p["nf_po"], p["l_po"], p["nf_po"]),
         _m("XNO", "out", "vbn", "vss", "vss", N, wn, ln, p["n_os"]),
         f"CC out f2n {p['cc_ff']}f",
         f".ends {NAME}"]
    return "\n".join(L) + "\n"


GUARD_RING_UM2 = 500.0
LAYOUT_FACTOR = 2.5


def area_um2(**params) -> float:
    """Layout estimate (inbuf.area_um2 model): LAYOUT_FACTOR x gate area, Cc as MOM, ring."""
    import cmfb
    import inbuf
    p = sizes(**params)
    mom = p["cc_ff"] / cmfb.MOM_FF_PER_UM2 * cmfb.MOM_FACTOR
    return LAYOUT_FACTOR * inbuf.gate_area_um2(netlist(**params)) + mom + GUARD_RING_UM2
