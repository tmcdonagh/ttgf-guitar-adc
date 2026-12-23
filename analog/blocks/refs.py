# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""References (Plan 2 Task 5): ratiometric ppolyf_u_1k ladder + MOS decap + VCM pad resistor.

    from refs import netlist, DEFAULTS, PORTS
    txt = netlist()     # defines refs_cdiff, refs_cvcm, then ".subckt refs vdd vss vrefp vcm vrefn vcm_pad"

Port order (fixed):

    vdd vss vrefp vcm vrefn vcm_pad

`vcm` is the internal VCM node (what Cs1n, the Cdac reset and the CMFBs use); `vcm_pad`
goes to ua[2]. The refs.vcm_pad_r_ohm (500 ohm) series resistance is INSIDE the block, as a
Kelvin pair: the VCM divider mid point `dm` feeds the pad through one 500 ohm (XRPADL) and
`vcm` is taken FROM the pad through a second 500 ohm (XRPADV) that carries no DC current.
Board (docs/analog-arch.md (c)): >= refs.vcm_ext_uf_min (1 uF) on ua[2], the demo board's
10 kohm pull-down on ua[2] OFF, and pad leakage <= ~300 nA: the divider Thevenin is
50.5 kohm, so 1 uA of leakage moves VCM by 50 mV (refs.tol_mv = 15 allows ~300 nA).

VCM (Task 5 review, ruling R8). VCM has its OWN high-impedance divider (2 x 100 kohm,
4 + 4 units of ppolyf_u_1k 1 x 24.1 um, 16.5 uA), separate from the 33 kohm reference
ladder. Why: between the macro's ua[2] pin and the 1 uF there is always shared resistance
R_s (TT analog routing/mux, ESD, bond wire, package; refs.pad_path_r_ohm = 500 ASSUMED). The
pin then sits on the divider R_s / (R_thevenin + 500 + R_s) above the RC pole, whatever
the cap is. With the ladder's 8.25 kohm mid tap that is 0.5 x 500/9250 = -31 dB (fails
refs.vcm_psrr_db_min and vcm_noise_uvrms_max). With a 50 kohm Thevenin it is -46 dB plus the
/2, and the pole drops to ~3 Hz. Both dividers are pure 1/2 ratios of identical units, so
(VREFP + VREFN)/2 - VCM stays ~0 (only mismatch moves it). The ladder mid tap `lm` is now an
internal ladder node only.
(Earlier revisions: a single 500 ohm from the ladder tap to the pad gave -31 dB at `vcm`
even with an ideal cap; the Kelvin pair on the ladder tap fixed that but not R_s.)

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
The two pad resistors: ppolyf_u_1k W 2.35 um x L 1.0 um (~500 ohm) each. (They were 2 x 0.82
until Task 12; the resistor rules want L >= 1 um.)

Area estimate (refs.area_um2_max = 8500, re-allocated in the Task 5 review), area_um2():
each 27-unit cap array as 3 rows x 9 abutting 10 x 10 um fingers at the GF180 rule pitch
(shared S/D strip 0.52 um, W overhead 0.99 um; constants below cite the DRC rules) inside
a 1.3 um tap ring = 3480 um^2 each (1.29 x gate area); resistors (ladder 22 x 2 x 2.785,
2 pad R, divider 8 x 1 x 24.1 um, + 2 um heads, x 2 for HRES spacing / dummies / RES_MK)
1080 um^2 -> 8040 um^2.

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
    rpad_w=2.35, rpad_l=1.0,     # each of the two Kelvin pad resistors, um (~500 ohm; HRES L >= 1)
    vd_w=1.0, vd_l=24.1,         # VCM divider unit ppolyf_u_1k, um (~25 kohm; HRES.2 W >= 1)
    vd_n=4,                      # units per divider half: 2 x 100 kohm, Thevenin 50 kohm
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
    # VCM divider: its own high-impedance pair (ruling R8), not the reference ladder
    vd = f"ppolyf_u_1k r_length={p['vd_l']}u r_width={p['vd_w']}u"
    chain = (["vdd"] + [f"d{i}" for i in range(1, p["vd_n"])] + ["dm"]
             + [f"d{i}" for i in range(p["vd_n"] + 1, 2 * p["vd_n"])] + ["vss"])
    L += [f"XD{i} {chain[i]} {chain[i + 1]} vss {vd}" for i in range(2 * p["vd_n"])]
    rp = f"ppolyf_u_1k r_length={p['rpad_l']}u r_width={p['rpad_w']}u"
    L += [f"XRPADL dm vcm_pad vss {rp}",          # divider mid -> pad (feeds the ext cap)
          f"XRPADV vcm vcm_pad vss {rp}",         # pad -> internal VCM (no DC current)
          "XCD vrefp vrefn vss refs_cdiff",
          "XCV vcm vss refs_cvcm",
          f".ends {NAME}"]
    return "\n".join(L) + "\n"


# Area model from the GF180MCU DRC deck (libs.tech/klayout/tech/drc/rule_decks):
# MOS-cap fingers abut and share S/D strips: strip = contact CO.1 0.22 + 2 x CO.7 0.15
# (contact to gate) = 0.52 um per finger in L. In W: poly end cap PL.4 0.22 on one side,
# gate contact head CO.8 0.17 + CO.3 0.07 + CO.1 0.22 + 0.07 = 0.53 on the other, plus
# poly space PL.3a 0.24 between rows. Each cap array gets a substrate-tap ring RING_UM wide
# (tap COMP + CO.4 enclosures + DF.3a 0.28 spacing, rounded up to 1.3 um).
SD_STRIP_UM = 0.22 + 2 * 0.15
W_OVERHEAD_UM = 0.22 + 0.53 + 0.24
RING_UM = 1.3
CAP_ROWS = 3             # each 27-unit cap as 3 rows x 9 fingers
RES_PITCH_FACTOR = 2.0   # resistor arrays: HRES.3 0.4 um spacing, dummies, RES_MK margin
RES_HEAD_UM = 2.0        # contact head length per end


def _cap_array_um2(m, w, l, rows=CAP_ROWS):
    cols = -(-m // rows)
    x = cols * (l + SD_STRIP_UM) + SD_STRIP_UM
    y = rows * (w + W_OVERHEAD_UM)
    return (x + 2 * RING_UM) * (y + 2 * RING_UM)


def area_um2(**params) -> float:
    p = {**DEFAULTS, **params}
    caps = (_cap_array_um2(p["m_diff"], p["cap_w"], p["cap_l"])
            + _cap_array_um2(p["m_vcm"], p["cap_w"], p["cap_l"]))
    res = (sum(TAPS) * p["r_w"] * (p["r_l"] + 2 * RES_HEAD_UM)
           + 2 * p["rpad_w"] * (p["rpad_l"] + 2 * RES_HEAD_UM)
           + 2 * p["vd_n"] * p["vd_w"] * (p["vd_l"] + 2 * RES_HEAD_UM)) * RES_PITCH_FACTOR
    return caps + res
