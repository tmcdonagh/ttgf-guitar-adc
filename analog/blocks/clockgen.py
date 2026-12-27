# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""Non-overlapping two-phase clock generator (Plan 2 Task 7), gf180mcu 7-track std cells.

    from clockgen import netlist, INCLUDE
    deck = INCLUDE + "\\n" + netlist()   # ".subckt clkgen vdd vss mod_clk p1 p1d p2 p2d
                                         #  p1b p1db p2b p2db cmp_clk"

Std cells: gf180mcu_fd_sc_mcu7t5v0, whose spice netlist ships in the PDK at
    $PDK_ROOT/gf180mcuD/libs.ref/gf180mcu_fd_sc_mcu7t5v0/spice/gf180mcu_fd_sc_mcu7t5v0.spice
(STD_CELL_SPICE; ~/.ciel is mounted at the same path in the container). The cells are
built from nfet_05v0 / pfet_05v0, which the corner sections of sm141064.ngspice define,
so the MOS corner of the deck applies to them too. Include it once per deck (INCLUDE),
after spice.py's model libraries.

Circuit: the classic cross-coupled NOR2 generator with a bottom-plate (delayed) phase per
side. a = buffered mod_clk, ab = its inverse.
    n1 = NOR2(ab, p2d) -> CHAIN_NO -> y1 -> drivers -> p1 / p1b           (early phase 1)
                          y1 -> CHAIN_ADV -> y1d -> drivers -> p1d / p1db  (delayed phase 1)
    n2 = NOR2(a,  p1d) -> ... the same for p2 / p2b, p2d / p2db
    cmp_clk = buf_2(y1)              (fires with p1, after p2d is off)
Drivers: y -> buf_8 -> z; z -> inv_8 -> clkinv_16 -> p (active high); z -> clkinv_8 -> pb;
and clkinv_8 both ways between p and pb. The two halves of a switch must stop conducting
together: whatever charge does not cancel splits by the switch resistance at the input, which
depends on the input voltage, so it is distortion. With clkinv_16 on pb and no pair, pb led by
0.18 ns: -84 dBc typical, -76 dBc at ff -40 C. The sizes put the moment the pMOS stops (pb at a
quarter of VDD) up to 0.1 ns after the nMOS (p at three quarters), with the drawn wiring.
- Non-overlap: each side waits for the other side's delayed phase (p1d / p2d, the last
  switches to open). It is NOR2 + CHAIN_NO + drivers.
- Advance: CHAIN_ADV. The early phase opens first, so its bottom-plate charge is frozen
  before the input-side switch opens.
Delays are std-cell delays: they spread ~2.7x from ff -40 C 3.6 V to ss 125 C 3.0 V. The
chains are sized so that the strict minimums hold at the fast end while the 50 % maximums
and the phi2 window hold at the slow end (ruling R16, analog/results/clockgen.txt).

Phase map (consumers; mod_clk high = phi1 = sample, low = phi2 = integrate):
    p1  / p1b   early phi1: int1 / int2 Cs op-amp-side plate to VCM (bottom-plate switch);
                sc_cmfb phi1 / phi1b
    p1d / p1db  delayed phi1: Cs input-side plate to the input (int1: Vin, int2: x1);
                Cdac bottom plates reset to VCM
    p2  / p2b   early phi2: Cs op-amp-side plate to the summing node; sc_cmfb phi2 / phi2b
    p2d / p2db  delayed phi2: Cs input-side plates shorted / to VCM; dacsel ph (-> the
                Cdac bottom plate VREFP / VREFN TGs through selp/selpb, seln/selnb)
    cmp_clk     cmp clk (evaluate in phi1, reset in phi2; q held by the NOR latch)
codec_core samples q on the clk edge where mod_clk falls, at the end of phi1
(test_cmp_timing_contract).
"""
from __future__ import annotations

import functools
import os
import re
import sys
from collections import Counter

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                "sim"))
from spice import MODEL_DIR  # noqa: E402

LIB = "gf180mcu_fd_sc_mcu7t5v0"
PREFIX = LIB + "__"
_REF = os.path.normpath(os.path.join(MODEL_DIR, "..", "..", "libs.ref", LIB))
STD_CELL_SPICE = os.path.join(_REF, "spice", f"{LIB}.spice")
STD_CELL_LEF = os.path.join(_REF, "lef", f"{LIB}.lef")
STD_CELL_PEX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "stdcells_pex.spice")
INCLUDE_BARE = f".include '{STD_CELL_SPICE}'"     # no internal wiring: delay cells 2 x too fast
INCLUDE = f".include '{STD_CELL_PEX}'"            # analog/sim/stdcell_pex.py

NAME = "clkgen"
PORTS = ("vdd", "vss", "mod_clk", "p1", "p1d", "p2", "p2d", "p1b", "p1db", "p2b", "p2db",
         "cmp_clk")
# Sized in Task 12 with extracted cells. (Task 7 had dlyd + dlyb and dlyd, sized with the PDK's
# bare netlists: the real delays are 2 x those, and phi2 at ss shrank from 68.4 to 53.6 ns.)
CHAIN_NO = ("buf_2", "dlyb_1", "dlya_1")    # non-overlap delay (after the NOR2)
CHAIN_ADV = ("dlya_1", "dlya_1")    # bottom-plate advance
CHAIN_IN = ("dlyb_1", "dlya_1")     # mod_clk input delay: more time between codec_core's falling clk
                                    # edge (supply kick) and the sampling instant; ff -40 needs 1 ns
BUF, PRE, DRV = "buf_8", "inv_8", "clkinv_16"   # output buffer / predriver / driver
DRVB, PAIR = "clkinv_8", "clkinv_8"             # pb driver / cross-coupled p <-> pb
UTILIZATION = 0.7                   # placement density for the area estimate


def cell(name: str, c: str, *pins: str) -> str:
    """One std-cell instance: signal pins in the cell's order, then VDD VNW VPW VSS."""
    return f"{name} {' '.join(pins)} vdd vdd vss vss {PREFIX}{c}"


ANTENNA = "antdio"


def antenna_netlist() -> str:
    """Diodes for two pins that reach only small gates, against charge from etching long wires."""
    return "\n".join([f".subckt {ANTENNA} a b vdd vss", cell("Xa", "antenna", "a"),
                      cell("Xb", "antenna", "b"), f".ends {ANTENNA}", ""])


def _chain(pref, i, o, cells):
    nodes = [i] + [f"{pref}_{k}" for k in range(len(cells) - 1)] + [o]
    return [cell(f"X{pref}{k}", c, nodes[k], nodes[k + 1]) for k, c in enumerate(cells)]


def _instances(chain_no, chain_adv):
    # the delay cells pass a rising edge faster than a falling one. Between two inverters that
    # lengthens phase 2 (OTA1's settling window, the tight one) instead of shortening it
    L = [cell("Xip", "inv_2", "mod_clk", "mb"), *_chain("in", "mb", "md", CHAIN_IN),
         cell("Xia", "inv_2", "md", "a"), cell("Xib", "inv_2", "a", "ab"),
         cell("Xn1", "nor2_1", "ab", "p2d", "n1"), cell("Xn2", "nor2_1", "a", "p1d", "n2")]
    for k in "12":
        L += _chain(f"no{k}", f"n{k}", f"y{k}", chain_no)
        L += _chain(f"ad{k}", f"y{k}", f"y{k}d", chain_adv)
        for s in ("", "d"):
            y, z = f"y{k}{s}", f"z{k}{s}"
            L += [cell(f"Xbuf{k}{s}", BUF, y, z),
                  cell(f"Xpre{k}{s}", PRE, z, f"zb{k}{s}"),
                  cell(f"Xdp{k}{s}", DRV, f"zb{k}{s}", f"p{k}{s}"),
                  cell(f"Xdn{k}{s}", DRVB, z, f"p{k}{s}b"),
                  cell(f"Xka{k}{s}", PAIR, f"p{k}{s}", f"p{k}{s}b"),
                  cell(f"Xkb{k}{s}", PAIR, f"p{k}{s}b", f"p{k}{s}")]
    L.append(cell("Xcc", "buf_2", "y1", "cmp_clk"))
    return L


def netlist(chain_no=None, chain_adv=None) -> str:
    """`.subckt clkgen` (PORTS). Needs INCLUDE in the deck."""
    inst = _instances(chain_no or CHAIN_NO, chain_adv or CHAIN_ADV)
    return "\n".join([f".subckt {NAME} " + " ".join(PORTS), *inst,
                      f".ends {NAME}"]) + "\n"


CHOPGEN = "chopgen"
CHOPGEN_PORTS = ("vdd", "vss", "p2b", "cha", "chab", "chb", "chbb")


def chopgen_netlist() -> str:
    """OTA1's chopping clock: mod_clk / 2, toggled when phase 2 ends (p2b rises), so OTA1 has
    all of phase 1 to settle again. cha and chb never overlap."""
    L = [cell("Xff", "dffq_1", "qb", "p2b", "q"), cell("Xiq", "inv_2", "q", "qb"),
         cell("Xna", "nor2_1", "q", "chb", "na"), cell("Xnb", "nor2_1", "qb", "cha", "nb"),
         cell("Xba", "buf_2", "na", "cha"), cell("Xbb", "buf_2", "nb", "chb"),
         cell("Xia", "inv_2", "cha", "chab"), cell("Xib", "inv_2", "chb", "chbb")]
    return "\n".join([f".subckt {CHOPGEN} " + " ".join(CHOPGEN_PORTS), *L,
                      f".ends {CHOPGEN}"]) + "\n"


def cell_counts() -> dict:
    return dict(Counter(ln.split()[-1][len(PREFIX):] for ln in _instances(CHAIN_NO, CHAIN_ADV)))


@functools.cache
def _lef_sizes() -> dict:
    txt = open(STD_CELL_LEF).read()
    return {m.group(1): float(m.group(2)) * float(m.group(3)) for m in re.finditer(
        rf"MACRO {PREFIX}(\S+).*?SIZE\s+([\d.]+)\s+BY\s+([\d.]+)", txt, re.S)}


def cell_area_um2(c: str) -> float:
    return _lef_sizes()[c]


def area_um2() -> float:
    """Sum of the LEF cell areas / UTILIZATION."""
    return sum(n * cell_area_um2(c) for c, n in cell_counts().items()) / UTILIZATION
