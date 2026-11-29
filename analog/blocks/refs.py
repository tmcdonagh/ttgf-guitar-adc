# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""References (Plan 2 Task 5): ratiometric ppolyf_u_1k ladder + MOS decap + VCM pad resistor.

    from refs import netlist, DEFAULTS, PORTS
    txt = netlist()     # defines refs_cdiff, refs_cvcm, then ".subckt refs vdd vss vrefp vcm vrefn vcm_pad"

Port order (fixed):

    vdd vss vrefp vcm vrefn vcm_pad

`vcm` is the internal VCM node (what Cs1n, the Cdac reset and the CMFBs use); `vcm_pad`
goes to ua[2]. The refs.vcm_pad_r_ohm (500 ohm) series resistor between them is INSIDE
the block, and it is a Kelvin arrangement: the ladder mid tap `lm` feeds the pad through
one 500 ohm (XRPADL) and `vcm` is taken FROM the pad through a second 500 ohm (XRPADV)
that carries no DC current. With a single R between the ladder tap/`vcm` and the pad,
`vcm` would sit on the divider Rpad / (8.25 kohm + Rpad): VDPWR/2 x 500/8750 = -31 dB flat
above ~1 kHz however big the external cap (measured 29.6-30.0 dB at 1 kHz, 3.4-3.5 uV rms
in-band noise: fails refs.vcm_psrr_db_min and refs.vcm_noise_uvrms_max). Taken from the
pad, `vcm` sees the full (8.25 k + 500) x 1 uF ~ 18 Hz pole. Pad/ESD/board kicks still
reach `vcm` only through 500 ohm into its 10 pF decap, and without the external cap `vcm`
still sits at VDD/2 through 1 kohm. The board must put >= refs.vcm_ext_uf_min (1 uF) on ua[2] and the demo board's
10 kohm pull-down on ua[2] must be off (docs/analog-arch.md (c)).

Topology (decision (c))
-----------------------
Ladder VDD - 3 - VREFP - 8 - VCM - 8 - VREFN - 3 - VSS units of one identical unit resistor
(ppolyf_u_1k, W 2 um x L 2.785 um, ~1.5 kohm incl. its two heads): 22 units, ~33 kohm,
refs.i_ladder_ua = 100 uA at 3.3 V. Identical series units make the taps a pure count ratio
(19/22, 1/2, 3/22): sheet corner, temperature (body tc1 -0.94e-3/K, heads -7.9e-3/K) and
VDD only scale the current, never the ratio; only random mismatch (not simulated) moves a
tap (W 2 um keeps the ladder small next to the decap; a W 4 um ladder would add ~1k um^2,
over the area budget). Each unit has its substrate terminal on vss.
Average Cdac load: refs.kick_ff x 1.2 V x fs = 3.1 uA out of VREFP into VREFN; with the
3.9 kohm tap Thevenin that is a ~10 mV droop of each outer tap (12 mV at res_ss), inside
refs.tol_mv = 15 (analog/results/refs.txt).

Decap (Task 4 MOS cap, ~4.0 fF/um^2 biased over 1 V): refs_cdiff = DEFAULTS["m_diff"]
nfet_03v3 10 x 10 um units, gate on VREFP, source/drain on VREFN, bulk vss (sees 2.4 V,
2.18 V at VDD 3.0: strong inversion); refs_cvcm = DEFAULTS["m_vcm"] units, gate on VCM,
S/D/B on vss (1.65 V, 1.5 V at VDD 3.0). The difference cap filters the spread without
tying VREFN to VDPWR. The VCM node's audio-band filtering comes from the external cap:
(8.25 kohm Thevenin + 500 ohm) x 1 uF -> ~18 Hz pole.
m = 27 units (10.8 pF typical, 10.35 pF at ss / VDD 3.0; 26 units gave 9.97 pF at ss).
The two pad resistors: ppolyf_u_1k W 2 um x L 0.82 um (~500 ohm) each.

Area estimate (refs.area_um2_max = 7000), area_um2(): decap gate area (m_diff + m_vcm) x
100 um^2 = 5400 um^2 x 1.15 (S/D contacts, spacing, shared ring) = 6210; ladder + 2 pad R
24 x 2 um x (L + 2 x 2 um heads) x 2 (spacing, dummies) = 643 -> ~6850 um^2 (tight: 2 %
under the allocation; the decap is 91 % of it).

Kick results (test_refs.py): the bit-dependent part of VREFP - VREFN is ~0.2 LSB per 1 %
of P/N Cdac mismatch (CM kick converted to differential by the asymmetric node caps: only
VREFN carries the decap's S/D junction), ~0.002 LSB (numerical floor) with no mismatch.
"""
from __future__ import annotations

NAME = "refs"
PORTS = ("vdd", "vss", "vrefp", "vcm", "vrefn", "vcm_pad")
TAPS = (3, 8, 8, 3)              # units VDD-VREFP, VREFP-VCM, VCM-VREFN, VREFN-VSS

DEFAULTS = dict(
    r_w=2.0, r_l=2.785,          # unit ladder resistor ppolyf_u_1k, um (~1.5 kohm)
    rpad_w=2.0, rpad_l=0.82,     # VCM -> vcm_pad series resistor, um (~500 ohm)
    cap_w=10.0, cap_l=10.0,      # MOS decap unit (nfet_03v3), um
    m_diff=27,                   # units VREFP-VREFN (>= refs.decap_diff_pf at every corner)
    m_vcm=27,                    # units VCM-VSS (>= refs.decap_vcm_pf)
)


def netlist(**params) -> str:
    p = {**DEFAULTS, **params}
    unknown = set(params) - set(DEFAULTS)
    if unknown:
        raise TypeError(f"unknown refs params {sorted(unknown)}")
    cap = f"w={p['cap_w']}u l={p['cap_l']}u"
    L = [".subckt refs_cdiff p n vss",
         f"XC n p n vss nfet_03v3 {cap} m={p['m_diff']}",
         ".ends refs_cdiff",
         ".subckt refs_cvcm v vss",
         f"XC vss v vss vss nfet_03v3 {cap} m={p['m_vcm']}",
         ".ends refs_cvcm",
         f".subckt {NAME} " + " ".join(PORTS)]
    nodes = ["vdd", "vrefp", "lm", "vrefn", "vss"]     # lm: ladder mid tap
    k = 0
    for seg, n_units in enumerate(TAPS):
        a, b = nodes[seg], nodes[seg + 1]
        for u in range(n_units):
            na = a if u == 0 else f"l{seg}_{u}"
            nb = b if u == n_units - 1 else f"l{seg}_{u + 1}"
            L.append(f"XR{k} {na} {nb} vss ppolyf_u_1k r_length={p['r_l']}u r_width={p['r_w']}u")
            k += 1
    rp = f"ppolyf_u_1k r_length={p['rpad_l']}u r_width={p['rpad_w']}u"
    L += [f"XRPADL lm vcm_pad vss {rp}",          # ladder mid tap -> pad (feeds the ext cap)
          f"XRPADV vcm vcm_pad vss {rp}",         # pad -> internal VCM (no DC current)
          "XCD vrefp vrefn vss refs_cdiff",
          "XCV vcm vss refs_cvcm",
          f".ends {NAME}"]
    return "\n".join(L) + "\n"


CAP_FACTOR = 1.15        # MOS-cap array: S/D contacts, spacing, shared ring
RES_PITCH_FACTOR = 2.0   # resistor array: spacing + dummies
RES_HEAD_UM = 2.0        # contact head length per end


def area_um2(**params) -> float:
    p = {**DEFAULTS, **params}
    caps = (p["m_diff"] + p["m_vcm"]) * p["cap_w"] * p["cap_l"] * CAP_FACTOR
    res = (sum(TAPS) * p["r_w"] * (p["r_l"] + 2 * RES_HEAD_UM)
           + 2 * p["rpad_w"] * (p["rpad_l"] + 2 * RES_HEAD_UM)) * RES_PITCH_FACTOR
    return caps + res
