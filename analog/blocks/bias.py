# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""Bias generator (Plan 2 Task 5): beta multiplier (constant-gm) + startup + NMOS output mirrors.

    from bias import netlist, DEFAULTS, PORTS
    txt = netlist()                 # ".subckt bias vdd vss ibn_ota1 ibn_ota2 ibn_inbuf ibn_probebuf"

Port order (fixed; consumers wire by name):

    vdd vss ibn_ota1 ibn_ota2 ibn_inbuf ibn_probebuf

Every output is an **NMOS current sink** (the drain of an nfet_03v3 mirror whose source is
vss): the consumer's node is pulled down by the current in specs.yaml:

    ibn_ota1      bias.i_ota1_ua      80 uA   OTA1 tail (NMOS input pair: wire straight to the
                                              pair's common source, or into a PMOS diode)
    ibn_ota2      bias.i_ota2_ua      20 uA   OTA2 tail
    ibn_inbuf     bias.i_inbuf_ua    100 uA   input buffer tail
    ibn_probebuf  bias.i_probebuf_ua 300 uA   probe buffer; the consumer gates it with a series
                                              switch (ui[6]); an open output draws no current

The currents are read from analog/specs.yaml at netlist() time (single source of truth); each
must be an integer multiple of bias.iref_ua (unit mirror device). A consumer that needs a
PMOS-source current mirrors one of these through its own PMOS diode (or a later task adds a
`ibp_<k>` output: netlist(outputs=...) takes (port, uA, "n"|"p") tuples; "p" outputs are
PMOS sources mirrored from the core PMOS gate).
Compliance: the sinks are 4/2 um units at gm/ID ~ 7 (VDSAT ~ 0.25 V); they hold the current
down to ~0.3 V at the output (analog/results/bias.txt lists I vs Vout). Currents are measured
at bias.vout_test_v = 0.6 V.

Topology
--------
Core (decision (e), docs/analog-arch.md): NMOS XN1 (W/L 20/2, diode) and XN2 (4 x XN1) with
a ppolyf_u_1k resistor XR in XN2's source; PMOS 1:1 mirror XP1/XP2 (16/4). The loop forces
I(XN1) = I(XN2) = iref with VGS1 - VGS2 = iref * R. The core runs at gm/ID ~ 13 (moderate
inversion: same region as the OTA input pairs at gm/ID ~ 12), so gm(XN1) lies between
ln(K)/R (weak) and 2(1 - 1/sqrt K)/R (strong): the bias holds gm ~ 1/R, which makes the OTA
settling tau ~ RC (decision (e)). R ~ 6.5 kohm (XR: 2 um wide x DEFAULTS["r_l"] = 12.6 um,
trimmed so ibn_ota1 = 80 uA at typical 27 C 3.3 V, 0.6 V out). Sizing from devices.size_for():
nfet_03v3 L=2 gm/ID 12.7 at 10 uA -> W = 18 um (20 used); pfet_03v3 L=4 gm/ID ~6 -> W 29 um
for 10 uA; 16 um used (gm/ID ~ 5, strong inversion: lower 1/f and gm-noise in the mirror,
VSG ~ 1.1 V).
Reference leg: XP3 (= XP1) copies iref into the unit NMOS diode XN3 (4/2 um, gm/ID ~ 7;
devices.size_for(nfet_03v3, 2, 6, 10 uA) = 3.0 um, so 4 um sits at gm/ID ~ 7). Each output is
m = I/iref copies of XN3 (8, 2, 10, 30), so mirror ratios are exact unit multiples. The
moderate/strong-inversion units (rather than gm/ID 13 like the core) keep the mirror's
VT-mismatch error and its current noise (gm/ID x vn) low.

Startup: XS1 (pfet 0.5/50 um, gate at vss) is a weak always-on pull-up on node `su`; XS2
(nfet, gate on the core NMOS gate n1) pulls `su` to vss once the core conducts; while the core
is dead `su` is high and XS3 (nfet, gate su) pulls the PMOS gate `pg` down, which forces
current into XN1 and kicks the loop out of the zero-current state. In operation XS3 is off
(su ~ 7 mV) and only XS1's ~0.7 uA flows. (A 1/20 um pull-up gave 3.4 uA, more than the
4/2 um sense device sinks at the core VGS, so the injector stayed on: 17 uA core.)
Startup settles to +-5 % at 4.9-6.2 us after the ramp starts at every corner / temperature.

Measured (analog/results/bias.txt). Output current spread over 5 corners (matched
resistor corner, spice.RES_CORNER) x -40/27/125 C x 3.0-3.6 V: -40.7 % / +98.0 % -- the
spread a gm-holding bias must have (I ~ n UT ln K / R ~ T/R, the poly sheet is +-20 % and
falls with T). MOS corners move it < 3 %, VDD +-1.2 %; the resistor corner and temperature
are everything. Ruling R6: bias.spread_pct_max (30 %) applies to the constant-gm figure of
merit, gm of the core NMOS XN1 (gm/ID ~ 13, carrying the iref every output mirrors): measured
-21 % / +29 % (PASS). The raw current spread is held to bias.i_spread_lo_pct_max /
i_spread_hi_pct_max (-45 / +100 %); Tasks 6/9 must design slew and headroom for the low end
(-41 %) and power and compliance for the high end (~2x at ff/res_ff/125 C).
Supply current 31 uA at 3.3 V (core 2 x 10, leg 10, startup 0.7) plus the outputs.

Area estimate (bias.area_um2_max = 3000): gate area sum(W L m) = core 20x2x5 + 16x4x3 +
startup 0.5x50 + 8x1 + 1x1 + unit 4x2x51 = 200 + 192 + 34 + 408 = 834 um^2; resistor
2 x (12.6 + 8) um ~ 41 um^2. Layout factor 2.5 for diffusion, contacts, spacing and dummies
-> ~2190 um^2, plus a guard ring ~ 4 x 50 um x 2.5 um = 500 um^2 -> 2688 um^2 (area_um2()).
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import specs  # noqa: E402

NAME = "bias"
_S = specs.load()
IREF_UA = _S["bias.iref_ua"]
OUTPUTS = (("ibn_ota1", _S["bias.i_ota1_ua"], "n"),
           ("ibn_ota2", _S["bias.i_ota2_ua"], "n"),
           ("ibn_inbuf", _S["bias.i_inbuf_ua"], "n"),
           ("ibn_probebuf", _S["bias.i_probebuf_ua"], "n"))
PORTS = ("vdd", "vss") + tuple(p for p, _, _ in OUTPUTS)

DEFAULTS = dict(
    wn=20.0, ln=2.0, k=4,        # core NMOS XN1 (XN2 = k x XN1), um
    wp=16.0, lp=4.0,             # core PMOS mirror XP1/XP2 and leg XP3, um
    r_w=2.0, r_l=12.6,           # ppolyf_u_1k core resistor, um (R ~ 6.6 kohm)
    wu=4.0, lu=2.0,              # unit NMOS mirror device (one per iref), um
    wup=16.0, lup=4.0,           # unit PMOS output device (only for "p" outputs), um
    su_pu_w=0.5, su_pu_l=50.0,   # startup weak pull-up (pfet, gate at vss)
    su_sn_w=8.0, su_sn_l=1.0,    # startup sense (nfet, gate on the core gate n1)
    su_in_w=1.0, su_in_l=1.0,    # startup injector (nfet, pulls the PMOS gate low)
)


def _units(i_ua: float) -> int:
    m = i_ua / IREF_UA
    if abs(m - round(m)) > 1e-9 or round(m) < 1:
        raise ValueError(f"output current {i_ua} uA is not an integer multiple of iref {IREF_UA} uA")
    return int(round(m))


def netlist(outputs=OUTPUTS, **params) -> str:
    """`.subckt bias vdd vss <outputs...>` (default ports: PORTS)."""
    p = {**DEFAULTS, **params}
    unknown = set(params) - set(DEFAULTS)
    if unknown:
        raise TypeError(f"unknown bias params {sorted(unknown)}")
    ports = " ".join(["vdd", "vss"] + [o[0] for o in outputs])
    L = [f".subckt {NAME} {ports}",
         "* beta-multiplier core",
         f"XP1 n1 pg vdd vdd pfet_03v3 w={p['wp']}u l={p['lp']}u",
         f"XP2 pg pg vdd vdd pfet_03v3 w={p['wp']}u l={p['lp']}u",
         f"XN1 n1 n1 vss vss nfet_03v3 w={p['wn']}u l={p['ln']}u",
         f"XN2 pg n1 sr vss nfet_03v3 w={p['wn']}u l={p['ln']}u m={p['k']}",
         f"XR sr vss vss ppolyf_u_1k r_length={p['r_l']}u r_width={p['r_w']}u",
         "* startup",
         f"XS1 su vss vdd vdd pfet_03v3 w={p['su_pu_w']}u l={p['su_pu_l']}u",
         f"XS2 su n1 vss vss nfet_03v3 w={p['su_sn_w']}u l={p['su_sn_l']}u",
         f"XS3 pg su vss vss nfet_03v3 w={p['su_in_w']}u l={p['su_in_l']}u",
         "* reference leg: iref into the unit NMOS diode",
         f"XP3 nb pg vdd vdd pfet_03v3 w={p['wp']}u l={p['lp']}u",
         f"XN3 nb nb vss vss nfet_03v3 w={p['wu']}u l={p['lu']}u",
         "* outputs"]
    for name, i_ua, pol in outputs:
        m = _units(i_ua)
        if pol == "n":
            L.append(f"XO_{name} {name} nb vss vss nfet_03v3 w={p['wu']}u l={p['lu']}u m={m}")
        elif pol == "p":
            L.append(f"XO_{name} {name} pg vdd vdd pfet_03v3 w={p['wp']}u l={p['lp']}u m={m}")
        else:
            raise ValueError(f"polarity {pol!r} (want 'n' or 'p')")
    L.append(f".ends {NAME}")
    return "\n".join(L) + "\n"


GUARD_RING_UM2 = 500.0
LAYOUT_FACTOR = 2.5


def area_um2(outputs=OUTPUTS, **params) -> float:
    """Layout estimate: LAYOUT_FACTOR x (gate area + resistor) + guard ring (docstring)."""
    p = {**DEFAULTS, **params}
    gates = (p["wn"] * p["ln"] * (1 + p["k"]) + 3 * p["wp"] * p["lp"]
             + p["su_pu_w"] * p["su_pu_l"] + p["su_sn_w"] * p["su_sn_l"]
             + p["su_in_w"] * p["su_in_l"] + p["wu"] * p["lu"])
    for _, i_ua, pol in outputs:
        m = _units(i_ua)
        gates += m * (p["wu"] * p["lu"] if pol == "n" else p["wp"] * p["lp"])
    res = p["r_w"] * (p["r_l"] + 2 * 4)          # body + ~4 um of head per end
    return LAYOUT_FACTOR * (gates + res) + GUARD_RING_UM2
