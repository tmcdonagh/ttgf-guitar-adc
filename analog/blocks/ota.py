# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""OTA1 / OTA2 (Plan 2 Task 6): fully differential folded cascode, PMOS input pair.

    from ota import netlist, DEFAULTS, PORTS
    txt = netlist()                 # OTA1: ".subckt ota_fc vdd vss inp inn outp outn cmfb_ctl ibias"
    txt = netlist(scale=0.25)       # OTA2 (specs.yaml ota2.scale)

Port order (fixed): vdd vss inp inn outp outn cmfb_ctl ibias

- `ibias`: wire to the bias block's NMOS sink (`ibn_ota1` 80 uA / `ibn_ota2` 20 uA). It is
  the drain and gate of the OTA's own PMOS diode XPD, so the node sits at VDD - VSG ~ VDD -
  1.0 V (far above the sink's ~0.35 V compliance). Every OTA current is a unit ratio of it.
- `scale`: every device is built from identical units (UNITS = 4 minimum); a scaled OTA has
  scale x the units of each device (OTA2 = a quarter of OTA1's fingers), so all densities,
  node voltages and the CM balance are the same. Exception: the two small cascode-bias
  diodes XNC/XPC keep W and stretch L by 1/scale (see _diode; OTA2's W would be < 0.22 um).
  The bias (the caller's sink) must scale with it.
- `ibias` is also the **CMFB reference** (sc_cmfb `vbias_ref`): cmfb_ctl drives
  n_top_ctl of the n_top_fix + n_top_ctl units of each top PMOS source; the other units'
  gate is ibias. All are XPD units, so the output CM balances at cmfb_ctl ~ ibias (trimmed by
  top_trim to within +-4 mV over corners). The SC CMFB only refreshes its Cs onto ibias:
  no DC current. inp up -> outp up.

Why a PMOS input pair (Task 4 flicker data): pfet_03v3 flicker corner 20.9 kHz vs nfet_03v3
189 kHz at W40/L2, 50 uA, i.e. ~9x less 1/f power for the same gate area. The pair keeps the
bias block's gm-replica geometry (bias.fom_*: W 56.5 / L 0.5 um, bulk = source); it runs at
60 uA (gm/ID ~10.8, not the replica's 40 uA / 12.5), so test_ota.py::test_pair_gm_spread
re-checks the R9 spread on the real pair. Its W x L is capped by the input cap
(ota1.cin_ff_max, the OTA's share of loop.cp_ff), which also caps its 1/f noise: the pair
alone gives ~6 uV rms in band (ruling R11: ota1.noise_uvrms_max 6 -> 11).

Topology (scale 1, typical; currents in 2.5 uA units of XPD)
------------------------------------------------------------
    XPD  PMOS diode on ibias (32 units, 80 uA)        XPT  tail (48 units, 120 uA)
    XP1/XP2 input pair (60 uA each, bulk = tail), drains on the folding nodes f1/f2
    XN1/XN2 NMOS sinks on f1/f2 (52 NMOS units, I_s = 130 uA = I_tail/2 + I_b, L 4 um)
    XN3/XN4 NMOS cascodes f1 -> outn, f2 -> outp (gate vcn)
    XP5a/b, XP6a/b top PMOS sources (16 units on ibias + 12 on cmfb_ctl: I_b = 70 uA)
    XP7/XP8 PMOS cascodes (gate vcp)
    Bias legs (4 units, 10 uA each): XPL1 -> XNB diode (vbn, sink units); XPL2 -> XNC diode
    (vcn: a short-L weak diode, VGS = VGS(cascode) + V_DS(sink)); XNL3 (on vbn) -> XPC (vcp).
Tail 1.5 x ibias (ota1.tail_mirror_ratio): the FD folded cascode slews each output at only
I_tail/2 / CL, and at 80 uA the -50 % bias case (test_settle_half_bias) missed the 71 ns
window. I_b = 70 uA > I_tail/2 = 60 uA keeps the NMOS cascodes on in slew.
Headroom (VDD 3.0 V, +-0.8 V per side, bias current up to +90 % at hot fast corners):
0.7 V at each end for two devices; vcn/vcp diodes are sized so each device keeps VDS -
VDSAT >= ~0.04 V over the corners (worst: the NMOS cascode at sf/125 C).

Chopping (chop=True, OTA1 in the modulator; CHOP_PORTS)
------------------------------------------------------
The flicker noise of the pair, the sinks and the top sources was the largest noise in the
audio band (~30 uV with the PDK's worst-case flicker). Three choppers move it, and the
offsets with it, to the chopper frequency, mod_clk / 2 = 3.072 MHz, far above the band:
    XCI/XCJ  transmission gates in front of the pair's gates (gp, gn)
    XCF      between the folding nodes f1/f2 and the NMOS cascodes' sources e1/e2: undoes
             the pair's swap, and chops the sinks
    XCT      between the top sources c1/c2 and the PMOS cascodes' sources h1/h2
clockgen.chopgen_netlist() makes the clocks: they toggle when phase 2 ends, so a swap has all
of phase 1 to settle, and cha / chb never overlap. The cascodes are not chopped: their
noise and offset are divided by their own gain. still() parks the choppers for the benches.

Sizing (devices.size_for, typical tables): PMOS source unit L 1 gm/ID 10 at 2.5 uA -> 4.71
um; NMOS sink unit L 4 gm/ID 8 at 2.5 uA -> 2.91 um (long L: the sinks are the largest
1/f source after the pair); pair 56.5 / 0.5 um; cascodes L 0.5 at 70 uA: nfet 50 um
(gm/ID 14.7), pfet 90 um (gm/ID 12.1); test_ota.py::test_sizes_from_gmid checks these.
Junction caps: every unit gets AD/AS = W x DIFF_UM (multi-finger layout with shared
0.72 um diffusions) and PD/PS = W + 2 DIFF_UM, so the drain/source junctions are simulated
(the PDK subckt defaults are 0, i.e. no junction cap).
Measured: analog/results/ota1.txt (test_ota.py).
"""

from __future__ import annotations

import math

NAME = "ota_fc"
PORTS = ("vdd", "vss", "inp", "inn", "outp", "outn", "cmfb_ctl", "ibias")
DIFF_UM = 0.36          # AD/AS per um of W (shared 0.72 um S/D strips)
W_UNIT_MAX_UM = 50.0    # the PDK model bins stop at W = 100 um
UNITS = 4               # minimum unit count of every device (OTA2 = scale 1/4)

DEFAULTS = dict(
    # PMOS current sources: identical units (w_pu / l_s), one unit = I(ibias) / n_d
    w_pu=4.71, l_s=1.0,
    n_d=32,                      # XPD, the diode on ibias (80 uA: 2.5 uA per unit)
    n_t=48,                      # XPT tail (120 uA)
    n_top_fix=16, n_top_ctl=12,  # each top source: units on ibias / on cmfb_ctl (70 uA)
    n_leg=4,                     # XPL1 / XPL2 bias legs (10 uA)
    top_trim=1.06,               # top-unit W trim (centres the CM balance cmfb_ctl ~ ibias)
    # NMOS sinks: identical units (w_nu / l_sink), 2.5 uA per unit
    w_nu=2.91, l_sink=4.0,
    n_sink=52,                   # XN1 / XN2 (I_s = I_tail/2 + I_b = 130 uA)
    n_nb=4,                      # XNB vbn diode and XNL3 (10 uA)
    w_in=56.5, l_in=0.5,         # input pair, each
    w_cn=50.0, l_cn=0.5,         # NMOS cascodes
    w_cp=90.0, l_cp=0.5,         # PMOS cascodes
    w_vcn=0.4, l_vcn=0.5,        # XNC vcn diode (leg current; see _diode for scale)
    w_vcp=1.3, l_vcp=0.5,        # XPC vcp diode (leg current)
    # chopper switches (chop=True), L 0.28 um
    w_chn=2.0, w_chp=4.0,        # input: TG halves, on the summing nodes
    w_chf=16.0,                  # folding nodes: NMOS, under the NMOS cascodes
    w_cht=40.0,                  # top: PMOS, above the PMOS cascodes
)
CHOP_PORTS = ("cha", "chab", "chb", "chbb")
L_CH = 0.28


def still(txt: str) -> str:
    """A chopped OTA with its chopper parked, as `ota_fc` with the plain PORTS (test benches)."""
    p = " ".join(PORTS)
    return (txt.replace(f".subckt {NAME} ", ".subckt ota_ch ").replace(f".ends {NAME}", ".ends ota_ch")
            + f".subckt {NAME} {p}\nXch {p} vdd vss vss vdd ota_ch\n.ends {NAME}\n")


def _chop(name, ins, outs, typ, w, bulk, on, k):
    """Crossing switches: ins -> outs straight while on[0] conducts, crossed while on[1] does."""
    (a, b), (x, y) = ins, outs
    return [_dev(f"{name}{i}", x_, g, a_, bulk, typ, w, L_CH, k)      # 4 fingers each
            for i, (a_, x_, g) in enumerate(((a, x, on[0]), (b, y, on[0]),
                                             (a, y, on[1]), (b, x, on[1])), 1)]


def _geo(w: float) -> str:
    a = w * DIFF_UM
    return f"ad={a:.4g}p as={a:.4g}p pd={w + 2 * DIFF_UM:.4g}u ps={w + 2 * DIFF_UM:.4g}u"


def _units(name, d, g, s, b, typ, wu, l, n, k):
    """n identical units of wu x l at scale 1; k x n of them at scale k."""
    m = n * k
    if abs(m - round(m)) > 1e-9 or round(m) < 1:
        raise ValueError(f"{name}: scale {k} x {n} units is not a whole number of units")
    return f"{name} {d} {g} {s} {b} {typ} w={wu:.4g}u l={l:.4g}u m={round(m)} {_geo(wu)}"


def _dev(name, d, g, s, b, typ, w, l, k):
    """Device of width w at scale 1 as a multiple of UNITS units of <= W_UNIT_MAX_UM."""
    n = UNITS * max(1, math.ceil(w / (UNITS * W_UNIT_MAX_UM) - 1e-9))
    return _units(name, d, g, s, b, typ, w / n, l, n, k)


def _diode(name, d, s, typ, w, l, k):
    """The two small cascode-bias diodes: one device; a scaled OTA keeps W and stretches L
    by 1/k (W/L x k: the same density at k x the current) because W x k would fall below
    the 0.22 um minimum width for OTA2."""
    return f"{name} {d} {d} {s} {s} {typ} w={w:.4g}u l={l / k:.4g}u m=1 {_geo(w)}"


def sizes(scale: float = 1.0, **params) -> dict:
    unknown = set(params) - set(DEFAULTS)
    if unknown:
        raise TypeError(f"unknown ota params {sorted(unknown)}")
    if scale <= 0:
        raise ValueError(f"scale {scale} must be > 0")
    return {**DEFAULTS, **params}


def netlist(scale: float = 1.0, chop: bool = False, **params) -> str:
    """`.subckt ota_fc vdd vss inp inn outp outn cmfb_ctl ibias` (PORTS). chop: CHOP_PORTS
    follow; the input pair, the NMOS sinks and the top PMOS sources swap sides on them, so
    their offset and 1/f noise move to the chopping frequency."""
    p = sizes(scale, **params)
    k = scale
    P, N = "pfet_03v3", "nfet_03v3"
    wp, ls, wt = p["w_pu"], p["l_s"], p["w_pu"] * p["top_trim"]
    wn, lk = p["w_nu"], p["l_sink"]
    gp, gn, e1, e2, h1, h2 = (("gp", "gn", "e1", "e2", "h1", "h2") if chop else
                              ("inp", "inn", "f1", "f2", "c1", "c2"))
    L = [f".subckt {NAME} " + " ".join(PORTS + (CHOP_PORTS if chop else ())),
         "* bias input diode and tail",
         _units("XPD", "ibias", "ibias", "vdd", "vdd", P, wp, ls, p["n_d"], k),
         _units("XPT", "tail", "ibias", "vdd", "vdd", P, wp, ls, p["n_t"], k),
         "* PMOS input pair (bulk = source)",
         _dev("XP1", "f1", gp, "tail", "tail", P, p["w_in"], p["l_in"], k),
         _dev("XP2", "f2", gn, "tail", "tail", P, p["w_in"], p["l_in"], k),
         "* NMOS sinks and cascodes (f1 -> outn, f2 -> outp)",
         _units("XN1", "f1", "vbn", "vss", "vss", N, wn, lk, p["n_sink"], k),
         _units("XN2", "f2", "vbn", "vss", "vss", N, wn, lk, p["n_sink"], k),
         _dev("XN3", "outn", "vcn", e1, "vss", N, p["w_cn"], p["l_cn"], k),
         _dev("XN4", "outp", "vcn", e2, "vss", N, p["w_cn"], p["l_cn"], k),
         "* top PMOS sources (part on ibias, part on cmfb_ctl) and cascodes",
         _units("XP5a", "c1", "ibias", "vdd", "vdd", P, wt, ls, p["n_top_fix"], k),
         _units("XP5b", "c1", "cmfb_ctl", "vdd", "vdd", P, wt, ls, p["n_top_ctl"], k),
         _units("XP6a", "c2", "ibias", "vdd", "vdd", P, wt, ls, p["n_top_fix"], k),
         _units("XP6b", "c2", "cmfb_ctl", "vdd", "vdd", P, wt, ls, p["n_top_ctl"], k),
         _dev("XP7", "outn", "vcp", h1, "vdd", P, p["w_cp"], p["l_cp"], k),
         _dev("XP8", "outp", "vcp", h2, "vdd", P, p["w_cp"], p["l_cp"], k),
         "* bias legs: vbn, vcn, vcp",
         _units("XPL1", "vbn", "ibias", "vdd", "vdd", P, wp, ls, p["n_leg"], k),
         _units("XNB", "vbn", "vbn", "vss", "vss", N, wn, lk, p["n_nb"], k),
         _units("XPL2", "vcn", "ibias", "vdd", "vdd", P, wp, ls, p["n_leg"], k),
         _diode("XNC", "vcn", "vss", N, p["w_vcn"], p["l_vcn"], k),
         _units("XNL3", "vcp", "vbn", "vss", "vss", N, wn, lk, p["n_nb"], k),
         _diode("XPC", "vcp", "vdd", P, p["w_vcp"], p["l_vcp"], k)]
    if chop:
        A, Ab, B, Bb = CHOP_PORTS
        L += ["* choppers: input, folding nodes, top sources",
              *_chop("XCI", ("inp", "inn"), ("gp", "gn"), N, p["w_chn"], "vss", (A, B), k),
              *_chop("XCJ", ("inp", "inn"), ("gp", "gn"), P, p["w_chp"], "vdd", (Ab, Bb), k),
              *_chop("XCF", ("f1", "f2"), ("e1", "e2"), N, p["w_chf"], "vss", (A, B), k),
              *_chop("XCT", ("c1", "c2"), ("h1", "h2"), P, p["w_cht"], "vdd", (Ab, Bb), k)]
    L.append(f".ends {NAME}")
    return "\n".join(L) + "\n"


def currents_ua(scale: float = 1.0, i_bias_ua: float = 80.0, **params) -> dict:
    """Nominal branch currents (ideal mirrors) for an ibias sink of i_bias_ua."""
    p = sizes(scale, **params)
    u = i_bias_ua / (p["n_d"] * scale)
    k = scale
    top = (p["n_top_fix"] + p["n_top_ctl"]) * k * u * p["top_trim"]
    return dict(tail=p["n_t"] * k * u, pair=p["n_t"] * k * u / 2, top=top,
                sink=p["n_sink"] * k * u, leg=p["n_leg"] * k * u,
                total=i_bias_ua + p["n_t"] * k * u + 2 * top + 3 * p["n_leg"] * k * u)


GUARD_RING_UM2 = 500.0
LAYOUT_FACTOR = 2.5


def area_um2(scale: float = 1.0, **params) -> float:
    """Layout estimate (same model as bias.area_um2): LAYOUT_FACTOR x gate area + guard ring.
    The guard ring of a scaled OTA shrinks with the square root of its active area."""
    p = sizes(scale, **params)
    pmos_units = (p["n_d"] + p["n_t"] + 2 * p["n_leg"]
                  + 2 * p["top_trim"] * (p["n_top_fix"] + p["n_top_ctl"]))
    gates = (p["w_pu"] * p["l_s"] * pmos_units
             + p["w_nu"] * p["l_sink"] * 2 * (p["n_sink"] + p["n_nb"])
             + 2 * p["w_in"] * p["l_in"] + 2 * p["w_cn"] * p["l_cn"]
             + 2 * p["w_cp"] * p["l_cp"]
             + (p["w_vcn"] * p["l_vcn"] + p["w_vcp"] * p["l_vcp"]) / scale)
    return LAYOUT_FACTOR * scale * gates + GUARD_RING_UM2 * max(scale, 0.25) ** 0.5
