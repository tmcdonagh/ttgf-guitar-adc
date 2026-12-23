# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""Loop quantizer (Plan 2 Task 7): StrongARM latch + matched inverters + NOR SR latch.

    from comparator import netlist, PORTS
    txt = netlist()      # ".subckt cmp vdd vss inp inn clk q qb"

All devices are nfet_03v3 / pfet_03v3 (bulks on vss / vdd). The cell is self-biased: it
draws only dynamic current, so it has no bias port (test_comparator_half_bias).

    clk low  (reset):    PMOS resets pull op, on, dp, dn to VDD; tail off.
    clk high (evaluate): the tail discharges dp / dn through the input pair, the
                         cross-coupled pair regenerates, and one of op / on falls.
    inp > inn  ->  dp falls faster  ->  op falls  ->  s = INV(op) rises  ->  q = 1.

op and on each drive ONE identical inverter (s = INV(op), r = INV(on)). The inverters
isolate the regeneration nodes from the latch, so the latch state does not load either
side asymmetrically. Both inverters sit low in reset, which is the hold state of the
active-high NOR SR latch q = NOR(r, qb), qb = NOR(s, q). q / qb therefore hold the
decision through the whole reset phase (codec_core samples q at the end of phi1, and the
reset starts after that, phi2). A NAND latch hung directly on op / on loads them
asymmetrically: the prior art found 20-50 mV of hysteresis that way.

Polarity: q = 1 when inp > inn (1 = +full-scale feedback, global constraint).
"""
from __future__ import annotations

NAME = "cmp"
PORTS = ("vdd", "vss", "inp", "inn", "clk", "q", "qb")

# W / L in um. Input pair at L 0.5 um, for matching (offset is suppressed by the loop,
# comparator.offset_mv_max); everything else at minimum length, for speed.
DEFAULTS = dict(
    w_tail=8.0, l_tail=0.28,      # clocked tail
    w_in=6.0, l_in=0.5,           # input pair
    w_xn=2.0, w_xp=4.0,           # cross-coupled NMOS / PMOS (L = l_min)
    w_rst=1.0,                    # 4 reset PMOS (op, on, dp, dn)
    w_invn=1.0, w_invp=2.0,       # matched inverters
    w_norn=1.0, w_norp=4.0,       # NOR latch (series PMOS)
    l_min=0.28,
)

GUARD_RING_UM2 = 300.0
LAYOUT_FACTOR = 2.5      # gate area -> layout (same model as ota.py / bias.py)
DEVICE_UM2 = 12.0        # per device: contacts, spacing (small devices are contact limited)


def _p(params):
    unknown = set(params) - set(DEFAULTS)
    if unknown:
        raise ValueError(f"unknown parameters {sorted(unknown)}")
    return {**DEFAULTS, **params}


def _devices(p):
    """(name, d, g, s, b, type, W, L) for every device."""
    lm = p["l_min"]
    n, pf = "nfet_03v3", "pfet_03v3"
    D = [("MT", "t", "clk", "vss", "vss", n, p["w_tail"], p["l_tail"]),
         ("M1", "dp", "inp", "t", "vss", n, p["w_in"], p["l_in"]),
         ("M2", "dn", "inn", "t", "vss", n, p["w_in"], p["l_in"]),
         ("M3", "op", "on", "dp", "vss", n, p["w_xn"], lm),
         ("M4", "on", "op", "dn", "vss", n, p["w_xn"], lm),
         ("M5", "op", "on", "vdd", "vdd", pf, p["w_xp"], lm),
         ("M6", "on", "op", "vdd", "vdd", pf, p["w_xp"], lm)]
    for k, node in enumerate(("op", "on", "dp", "dn")):
        D.append((f"MR{k}", node, "clk", "vdd", "vdd", pf, p["w_rst"], lm))
    for nm, i, o in (("S", "op", "s"), ("R", "on", "r")):          # matched inverters
        D += [(f"MI{nm}n", o, i, "vss", "vss", n, p["w_invn"], lm),
              (f"MI{nm}p", o, i, "vdd", "vdd", pf, p["w_invp"], lm)]
    for nm, o, a, b in (("Q", "q", "r", "qb"), ("B", "qb", "s", "q")):   # NOR SR latch
        D += [(f"MN{nm}a", o, a, "vss", "vss", n, p["w_norn"], lm),
              (f"MN{nm}b", o, b, "vss", "vss", n, p["w_norn"], lm),
              (f"MN{nm}p1", f"x{nm}", a, "vdd", "vdd", pf, p["w_norp"], lm),
              (f"MN{nm}p2", o, b, f"x{nm}", "vdd", pf, p["w_norp"], lm)]
    return D


def netlist(**params) -> str:
    """`.subckt cmp` (PORTS) with DEFAULTS overridden by params."""
    p = _p(params)
    L = [f".subckt {NAME} " + " ".join(PORTS)]
    L += [f"X{nm} {d} {g} {s} {b} {t} w={w}u l={l}u" for nm, d, g, s, b, t, w, l in _devices(p)]
    L.append(f".ends {NAME}")
    return "\n".join(L) + "\n"


def area_um2(**params) -> float:
    """Layout estimate: LAYOUT_FACTOR x gate area + DEVICE_UM2 per device + guard ring."""
    D = _devices(_p(params))
    return (LAYOUT_FACTOR * sum(w * l for *_, w, l in D) + DEVICE_UM2 * len(D)
            + GUARD_RING_UM2)
