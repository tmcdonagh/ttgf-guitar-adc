# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""Guitar input buffer (Plan 2 Task 9): subckt `inbuf`, and the ui[5] bypass mux `inmux`.

    from inbuf import netlist, PORTS, MUX_PORTS
    txt = netlist()        # ".subckt inbuf vdd vss in out vcm en gain_sel ibias" + ".subckt inmux"

Ports (fixed, the brief's): vdd vss in out vcm en gain_sel ibias
- `in`    : ua[0] (the AC-coupled guitar, DC-biased to VCM by the external 1 Mohm). It sees
            only gates: the native pair XN2 and the PMOS pair XP2 (test_inbuf checks).
- `out`   : unity follower of `in` (inbuf.gain = 1), so its DC level is the input's, VCM. It
            drives the modulator's Cs1p through `inmux` (and inbuf.cl_ff of routing).
- `vcm`   : NOT connected inside. A follower needs no VCM: the output CM is the input's DC
            (VCM via the external 1 Mohm), and the VCM node (50 kohm Thevenin) must not carry
            DC / LF current. Kept for the interface (and a later gain step).
- `en`    : 1 = on. 0 = off: the bias input is opened, every mirror gate is pulled to its
            rail, `out` is high-Z (used when ui[5] selects the external path).
- `gain_sel`: FR-13 (ui[7]) is NOT implemented: tie it low; nothing inside connects to it.
            A VCM-referred x2 needs a feedback divider to a current-free VCM copy: a resistive
            divider to `vcm` draws u / R of signal current through the 50 kohm + 1 kohm VCM path
            (~1 % gain error and VCM ripple), a capacitive one needs ~pF of MOM plus a DC
            bias, a difference amplifier cannot take the +-0.6 V across its second pair, and
            a VCM buffer is a second amplifier: none fits inbuf.area_um2_max next to this
            buffer: deferred, ruling R26 (test_inbuf_gain_step checks the pin is inert).
- `ibias` : bias.netlist() `ibn_inbuf` (100 uA NMOS sink), into the PMOS diode XPD through
            the enable switch XSB. Every current here is a unit ratio of it.

Why this topology (docs/analog-arch.md (d), ruling R5)
-----------------------------------------------------
The input common-mode range is VCM +- 1.2 V = 0.3-2.7 V at VDD 3.0 V. The planned native
pair (nfet_06v0_nvt) alone cannot cover it at every corner: its VGS at 10 uA spreads by
~0.65 V over the MOS corners x -40..125 C (Task 9 sweep, W/L 20/8: +0.47 V at ss -40 C,
-0.18 V at ff 125 C at the bottom of the range). At ss / -40 C an input of 0.3 V would need
the pair's source below ground; at ff / 125 C the source sits above the gate and the drains
must stay within ~0.1-0.15 V of VDD. So:
- a native NMOS pair (W/L 10/3 x 3 each, 10 uA) with a high-headroom folded-cascode load
  (R5): PMOS folding sources on their own diode XPDF (gm/ID ~11, L 2) whose drains sit at
  VDD - I_leg x R - (VSG(XPVC) - VSG(XPC)) ~ VDD - 0.1 V (vcp leg: a ppolyf_u_1k resistor
  above a cascode-density PMOS diode; the bias's constant-gm current x poly R tracks the
  sources' VDSAT over corners). The pair length is a trade: shorter L (less dense) lowers
  the noise (more gm against the folding devices) and costs top headroom at ff / 125 C
  (THD at +-1.2 V: -87 dB at L 2, -90 dB at L 3 and 4, Task 9 sweep);
- a PMOS pair (pfet_03v3, bulk = source, 10 uA tail) for the bottom of the range, STEERED
  off above vs: the steering PMOS XPS takes the PMOS tail when the input is above vs = VGS
  of an NMOS diode (~0.66-0.92 V over corners: it tracks the native's threshold, high at
  ss, low at ff). Within +-0.6 V of VCM (thd_half) only the native pair is on; on the
  hardest strums (+-1.2 V) the PMOS pair takes over at the bottom (a smooth hand-over in
  simulation; test_inbuf_handover_offset injects a +-3 sigma Pelgrom pair offset, R27);
- both pairs fold into the same nodes: the native pair into the top PMOS sources, the PMOS
  pair into the bottom NMOS mirror (self-biased on x1, 10 kohm ppolyf_u_1k source
  degeneration: the mirror's 1/f, referred by (gm_load / gm_pair)^2, dominated the noise;
  degeneration lowers it without the gate cap of a large mirror, whose pole at x1 slowed
  the Cs-kick settling). Folding current 25 uA > the 20 uA tail, so the cascodes never cut
  off in slewing (at 15 uA the Cs-kick recovery missed the window). Single-ended at x2;
- a class-A second stage (NMOS driver XNO on x2, PMOS source XPO 100 uA) swings 0.3-2.7 V
  into the Cs kick; Ahuja compensation: Cc from out into the NMOS cascode source f2n (no
  RHP zero, no nulling resistor).
Measured: analog/results/inbuf.txt (test_inbuf.py).
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)              # cmfb / inbuf (area models)

NAME = "inbuf"
PORTS = ("vdd", "vss", "in", "out", "vcm", "en", "gain_sel", "ibias")
MUX = "inmux"
MUX_PORTS = ("vdd", "vss", "buf", "ext", "sel", "out")
DIFF_UM = 0.36


DEFAULTS = dict(
    n_d=20,                      # XPD diode units on ibias (bias.i_inbuf_ua / n_d per unit)
    w_pu=3.95, l_pu=0.5,         # PMOS unit (5 uA at gm/ID 10)
    w_nu=2.77, l_nu=2.0,         # NMOS unit (5 uA at gm/ID 8)
    n_tn=4,                      # native-pair tail (NMOS units)
    n_tp=2,                      # PMOS-pair tail (PMOS units, 10 uA while steered on)
    n_f=5,                       # top folding source, each side (folding units)
    w_fu=28.0, l_fu=2.0,         # folding PMOS unit (5 uA, gm/ID ~11), on its own diode XPDF
    n_o=20,                      # output-stage PMOS source (PMOS units)
    n_leg=1,                     # bias legs (vbn, vcn, vcp, vs)
    w_nat=10.0, l_nat=3.0, m_nat=3,   # native input pair, each (10 uA)
    w_pp=20.0, l_pp=1.0, m_pp=2,      # PMOS input pair, each (steered off above vs)
    w_ps=20.0, l_ps=1.0, m_ps=4,      # steering PMOS
    w_pc=100.0, l_pc=1.0,         # top PMOS cascodes
    r_vcp_l=15.0, r_vcp_w=1.0,   # ppolyf_u_1k in the vcp leg: f1p/f2p = VDD - I_leg x R
    w_nc=20.0, l_nc=0.5,         # bottom NMOS cascodes
    w_nf=2.77, l_nf=2.0, m_nf=5,  # bottom NMOS mirror (self-biased on x1)
    r_nf_l=10.0, r_nf_w=1.0,     # ppolyf_u_1k source degeneration of the bottom mirror (0 = none)
    w_no=10.0, l_no=0.5,         # output NMOS driver
    w_vcn=0.4, l_vcn=2.0,        # vcn diode (NMOS, weak)
    w_vs=4.0, l_vs=1.0,          # vs diode (NMOS): steering reference
    cc_ff=800.0,                 # Ahuja compensation cap out -> f2n (MOM)
    r_sn_l=1.0, r_sn_w=2.0,      # ppolyf_u_1k of the output snubber (0 = no snubber)
    w_sn=22.0, l_sn=5.0, m_sn=2,   # native NMOS as the snubber's capacitor
    nf_pc=1, nf_vc=1,            # fingers of the PMOS cascodes / the vcp diode (same total W);
                                 # the layout draws 4 and 2
    p_gate_os_v=0.0,             # TEST ONLY (R27): series offset on the PMOS pair's `in` gate;
                                 # 0 leaves the netlist text unchanged
)


def _geo(w):
    a = w * DIFF_UM
    return f"ad={a:.4g}p as={a:.4g}p pd={w + 2 * DIFF_UM:.4g}u ps={w + 2 * DIFF_UM:.4g}u"


def _m(name, d, g, s, b, typ, w, l, m=1):
    return f"{name} {d} {g} {s} {b} {typ} w={w:.4g}u l={l:.4g}u m={int(m)} {_geo(w)}"


def sizes(**params) -> dict:
    unknown = set(params) - set(DEFAULTS)
    if unknown:
        raise TypeError(f"unknown inbuf params {sorted(unknown)}")
    return {**DEFAULTS, **params}


def netlist(**params) -> str:
    """`.subckt inbuf` (PORTS) followed by `.subckt inmux` (MUX_PORTS)."""
    p = sizes(**params)
    P, N, NAT = "pfet_03v3", "nfet_03v3", "nfet_06v0_nvt"
    wp, lp, wn, ln = p["w_pu"], p["l_pu"], p["w_nu"], p["l_nu"]
    L = [f".subckt {NAME} " + " ".join(PORTS),
         "* enable: enb inverter, bias series switch, pull-ups / pull-downs when off",
         _m("XIEP", "enb", "en", "vdd", "vdd", P, 2, 0.28),
         _m("XIEN", "enb", "en", "vss", "vss", N, 1, 0.28),
         _m("XSB", "pb", "enb", "ibias", "vdd", P, 10, 0.28),
         _m("XSU", "pb", "en", "vdd", "vdd", P, 2, 0.28),
         _m("XSX", "x2", "enb", "vss", "vss", N, 2, 0.28),
         _m("XSN", "vbn", "enb", "vss", "vss", N, 2, 0.28),
         _m("XSF", "pf", "en", "vdd", "vdd", P, 2, 0.28),
         "* bias: PMOS diode on ibias (pb), units",
         _m("XPD", "pb", "pb", "vdd", "vdd", P, wp, lp, p["n_d"]),
         _m("XPL1", "vbn", "pb", "vdd", "vdd", P, wp, lp, p["n_leg"]),
         _m("XNB", "vbn", "vbn", "vss", "vss", N, wn, ln, p["n_leg"]),
         _m("XPL2", "vcn", "pb", "vdd", "vdd", P, wp, lp, p["n_leg"]),
         _m("XNVC", "vcn", "vcn", "vss", "vss", N, p["w_vcn"], p["l_vcn"]),
         _m("XNL3", "vcp", "vbn", "vss", "vss", N, wn, ln, p["n_leg"]),
         f"XRV vdd rv vss ppolyf_u_1k r_length={p['r_vcp_l']:.4g}u r_width={p['r_vcp_w']:.4g}u",
         _m("XPVC", "vcp", "vcp", "rv", "vdd", P, p["w_pc"] * 5 / 15 / p["nf_vc"], p["l_pc"], p["nf_vc"]),
         _m("XNL5", "pf", "vbn", "vss", "vss", N, wn, ln, p["n_leg"]),
         _m("XPDF", "pf", "pf", "vdd", "vdd", P, p["w_fu"], p["l_fu"]),
         _m("XPL4", "vs", "pb", "vdd", "vdd", P, wp, lp, p["n_leg"]),
         _m("XNVS", "vs", "vs", "vss", "vss", N, p["w_vs"], p["l_vs"]),
         "* native input pair (gate in / out), NMOS tail",
         _m("XN1", "f1p", "out", "tn", "vss", NAT, p["w_nat"], p["l_nat"], p["m_nat"]),
         _m("XN2", "f2p", "in", "tn", "vss", NAT, p["w_nat"], p["l_nat"], p["m_nat"]),
         _m("XNT", "tn", "vbn", "vss", "vss", N, wn, ln, p["n_tn"]),
         "* PMOS input pair (bottom of the range), tail, steering device",
         _m("XP1", "f1n", "out", "tp", "tp", P, p["w_pp"], p["l_pp"], p["m_pp"]),
         *([_m("XP2", "f2n", "in", "tp", "tp", P, p["w_pp"], p["l_pp"], p["m_pp"])]
           if p["p_gate_os_v"] == 0 else
           [_m("XP2", "f2n", "inos", "tp", "tp", P, p["w_pp"], p["l_pp"], p["m_pp"]),
            f"VOS inos in {p['p_gate_os_v']:.6g}"]),
         _m("XPS", "vss", "vs", "tp", "tp", P, p["w_ps"], p["l_ps"], p["m_ps"]),
         _m("XPT", "tp", "pb", "vdd", "vdd", P, wp, lp, p["n_tp"]),
         "* top folding sources + PMOS cascodes",
         _m("XPF1", "f1p", "pf", "vdd", "vdd", P, p["w_fu"], p["l_fu"], p["n_f"]),
         _m("XPF2", "f2p", "pf", "vdd", "vdd", P, p["w_fu"], p["l_fu"], p["n_f"]),
         _m("XPC1", "x1", "vcp", "f1p", "vdd", P, p["w_pc"] / p["nf_pc"], p["l_pc"], p["nf_pc"]),
         _m("XPC2", "x2", "vcp", "f2p", "vdd", P, p["w_pc"] / p["nf_pc"], p["l_pc"], p["nf_pc"]),
         "* bottom NMOS mirror (diode side x1) + cascodes",
         _m("XNC1", "x1", "vcn", "f1n", "vss", N, p["w_nc"], p["l_nc"]),
         _m("XNC2", "x2", "vcn", "f2n", "vss", N, p["w_nc"], p["l_nc"]),
         _m("XNF1", "f1n", "x1", "sn1", "vss", N, p["w_nf"], p["l_nf"], p["m_nf"]),
         _m("XNF2", "f2n", "x1", "sn2", "vss", N, p["w_nf"], p["l_nf"], p["m_nf"]),
         *([f"XRN1 sn1 vss vss ppolyf_u_1k r_length={p['r_nf_l']:.4g}u r_width={p['r_nf_w']:.4g}u",
            f"XRN2 sn2 vss vss ppolyf_u_1k r_length={p['r_nf_l']:.4g}u r_width={p['r_nf_w']:.4g}u"]
           if p["r_nf_l"] > 0 else ["Vsn1 sn1 vss 0", "Vsn2 sn2 vss 0"]),
         "* output stage",
         _m("XPO", "out", "pb", "vdd", "vdd", P, wp, lp, p["n_o"]),
         _m("XNO", "out", "x2", "vss", "vss", N, p["w_no"], p["l_no"]),
         ]
    if p["r_sn_l"] > 0:
        L += ["* output snubber: damps the ringing of the Cc loop (peaking_db_max)",
              f"XRSN out csn vss ppolyf_u_1k r_length={p['r_sn_l']:.4g}u r_width={p['r_sn_w']:.4g}u",
              _m("XCSN", "vss", "csn", "vss", "vss", NAT, p["w_sn"], p["l_sn"], p["m_sn"])]
    L += [f"CC out f2n {p['cc_ff']}f", f".ends {NAME}"]
    return "\n".join(L) + "\n" + mux_netlist()


MUX_TG = dict(wn=8.0, wp=16.0, l=0.28)     # um, 2x the loop TG (switches.TG)


def mux_netlist() -> str:
    """`.subckt inmux vdd vss buf ext sel out`: sel = 0 -> out = buf (inbuf.out), sel = 1
    -> out = ext (ua[1]). sel is ui[5]; its complement is made inside."""
    n, w, l = MUX_TG["wn"], MUX_TG["wp"], MUX_TG["l"]
    P, N = "pfet_03v3", "nfet_03v3"
    L = [f".subckt {MUX} " + " ".join(MUX_PORTS),
         _m("XIP", "selb", "sel", "vdd", "vdd", P, 2, 0.28),
         _m("XIN", "selb", "sel", "vss", "vss", N, 1, 0.28),
         _m("XBN", "out", "selb", "buf", "vss", N, n, l),
         _m("XBP", "out", "sel", "buf", "vdd", P, w, l),
         _m("XEN", "out", "sel", "ext", "vss", N, n, l),
         _m("XEP", "out", "selb", "ext", "vdd", P, w, l),
         f".ends {MUX}"]
    return "\n".join(L) + "\n"


FLT = "infilt"
FLT_PORTS = ("vss", "in", "out")
FILTER = dict(r_n=2, r_w=1.0, r_l=9.5, c_w=9.0, c_l=5.0, c_m=12)


def filter_netlist(**params) -> str:
    """`.subckt infilt vss in out`: RC low-pass between the pad and inbuf's gates. The chip's
    ground bounces against the board's at every clk edge, and the guitar is referred to the
    board; the capacitor (native NMOS, channel to vss) holds the buffer's input to the chip's
    ground meanwhile. r_n strips of ppolyf_u_1k in series, about 20 kohm."""
    unknown = set(params) - set(FILTER)
    if unknown:
        raise TypeError(f"unknown infilt params {sorted(unknown)}")
    p = {**FILTER, **params}
    node = ["in", *(f"r{i}" for i in range(1, p["r_n"])), "out"]
    L = [f".subckt {FLT} " + " ".join(FLT_PORTS),
         *(f"XR{i} {a} {b} vss ppolyf_u_1k r_length={p['r_l']:.4g}u r_width={p['r_w']:.4g}u"
           for i, (a, b) in enumerate(zip(node, node[1:]), 1)),
         _m("XC", "vss", "out", "vss", "vss", "nfet_06v0_nvt", p["c_w"], p["c_l"], p["c_m"]),
         f".ends {FLT}"]
    return "\n".join(L) + "\n"


GUARD_RING_UM2 = 500.0
LAYOUT_FACTOR = 2.5


def gate_area_um2(txt: str) -> float:
    """Sum of W x L x m over the MOS lines of a netlist (um^2)."""
    a = 0.0
    for ln in txt.splitlines():
        if ln.startswith("X") and "fet_" in ln:
            f = {kv.split("=")[0]: kv.split("=")[1] for kv in ln.split() if "=" in kv}
            if "w" in f:
                a += float(f["w"].rstrip("u")) * float(f["l"].rstrip("u")) * int(f.get("m", 1))
    return a


def area_um2(**params) -> float:
    """Layout estimate (bias.py / ota.py model): LAYOUT_FACTOR x (gate area of inbuf + inmux
    + the three ppolyf_u_1k resistors, body + 4 um heads), Cc as MOM (cmfb.MOM_FF_PER_UM2 x
    MOM_FACTOR) and a guard ring."""
    import cmfb
    p = sizes(**params)
    res = p["r_vcp_w"] * (p["r_vcp_l"] + 2 * 4) + 2 * p["r_nf_w"] * (p["r_nf_l"] + 2 * 4)
    mom = p["cc_ff"] / cmfb.MOM_FF_PER_UM2 * cmfb.MOM_FACTOR
    return LAYOUT_FACTOR * (gate_area_um2(netlist(**params)) + res) + mom + GUARD_RING_UM2
