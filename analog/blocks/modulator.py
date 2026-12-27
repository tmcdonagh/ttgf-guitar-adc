# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""Transistor-level 2nd-order 1-bit FD SC modulator (Plan 2 Task 8): subckt `dsm`.

    from modulator import netlist, PORTS, PHASE_PORTS, INCLUDE
    deck = INCLUDE + "\\n" + netlist()               # clocks="clkgen" (the real std-cell clkgen)
    deck = INCLUDE + "\\n" + netlist("ideal")        # phases from the testbench

Port order (fixed). The brief's ten ports come first, in its order; two (three groups) are
appended, the same principle as rulings R13 / R18 (a port the circuit cannot work without):

    vdd vss vinp vinn vrefp vcm vrefn mod_clk bit ibias  ibias2 fb  [p1 p1d p2 p2d p1b p1db
                                                                     p2b p2db cmp_clk]

- `ibias`  : OTA1's bias sink, bias.netlist() `ibn_ota1` (80 uA). It is also OTA1's CMFB
             vbias_ref (cmfb.py / ota.py contract).
- `ibias2` : appended. OTA2's bias sink `ibn_ota2` (20 uA, ota2.scale x OTA1): OTA2 has its
             own ibias / CMFB reference node (ota.py: the bias must scale with the OTA), so
             one `ibias` port cannot feed both OTAs.
- `bit`    : the comparator output q (1 = x2 > 0 = +full-scale feedback). It goes to
             codec_core `adc_bit_int`.
- `fb`     : appended. codec_core `adc_fb`, the DAC select input (dacsel fb). In the chip the
             feedback bit is the codec_core flop that samples `bit` on the clk edge where
             mod_clk falls (src/codec_core.v header); the modulator cannot make it itself
             without duplicating that flop, so it is an input (the testbench models the flop).
- `p1 .. cmp_clk` (clocks="ideal" only): the nine clkgen outputs, driven by ideal sources.
             The brief's corner sweeps use ideal phases (std-cell clocks make ngspice ~4x
             slower); `mod_clk` is then unused inside the subckt (kept so the port list is
             the same).

Circuit (docs/analog-arch.md (a), (b); model/ref_loading.py "separate"; phase map of
clockgen.py / the Task 7 report). Per side, x = p / n; s1x / s2x are the OTA summing nodes
(s1p = OTA1 `inn`, whose Ci goes to o1p; s1n = OTA1 `inp`):

  int1  Cs1x a1x-b1x (loop.cs_ff), Cdac1x d1x-b1x (loop.cdac_ff), Ci1x s1x-o1x (loop.ci_ff)
        p1d: a1p <- vinp, a1n <- vinn; d1x <- vcm (Cdac reset)
        p1 : b1x <- vcm (bottom-plate switch, shared by Cs1x and Cdac1x)
        p2d: a1p <-> a1n (top-plate short: only differential charge moves, decision (a));
             d1p <- vrefp if fb else vrefn, d1n <- the other (dacsel selp / seln)
        p2 : b1x -> s1x
  int2  the same with Cs2 (loop.cs2_ff) sampling o1p / o1n, Cdac2 (loop.cdac2_ff), Ci2
        (loop.ci2_ff), OTA2 = ota_fc at ota2.scale (subckt renamed ota_fc2)
  CMFB  sc_cmfb on each OTA (cmfb.cc_ff / cs_ff, OTA2 x ota2.scale; subckt sc_cmfb2), phi1 =
        p1, phi2 = p2, vbias_ref = that OTA's ibias node
  cmp   inp = o2p, inn = o2n, clk = cmp_clk, q = bit (qb gets the same comparator.load_ff as
        the codec pin puts on q, so the latch stays balanced)
  dacsel fb, ph = p2d -> selp/selpb, seln/selnb
Signs: x1 = o1p - o1n gains Cs1/Ci1 (vinp - vinn) = u/4 and loses Cdac1 (vrefp - vrefn)/Ci1
= FS/4 when fb = 1; x2 = o2p - o2n gains x1/4 and loses FS/8 (model/adc_behav.py order: v
from x2[n], used in the phi2 of cycle n).

Parasitics: loop.cp_ff (ASSUMED) at every OTA1 summing node, of which the OTA's own input
cap is ota1.cin_ff_max, so loop.cp_ff - ota1.cin_ff_max is explicit (as test_ota.py's
settling bench); OTA2 the same x ota2.scale. No other wiring parasitics (Tasks 10/11
extraction). Caps are ideal (MOM extraction in Task 10). Rdc (100 Gohm, tau 0.2 s) across
every Ci gives the summing nodes a DC operating point; it adds an integrator leak pole
below 1 Hz.
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
import specs  # noqa: E402
import clockgen  # noqa: E402
import cmfb  # noqa: E402
import comparator  # noqa: E402
import ota  # noqa: E402
import switches  # noqa: E402

NAME = "dsm"
BRIEF_PORTS = ("vdd", "vss", "vinp", "vinn", "vrefp", "vcm", "vrefn", "mod_clk", "bit",
               "ibias")
PORTS = BRIEF_PORTS + ("ibias2", "fb")
PHASE_PORTS = ("p1", "p1d", "p2", "p2d", "p1b", "p1db", "p2b", "p2db", "cmp_clk")
INCLUDE = clockgen.INCLUDE          # std cells (clkgen, dacsel): once per deck
OTA2 = "ota_fc2"
CMFB2 = "sc_cmfb2"
CHOP = True                         # OTA1 chopped at mod_clk / 2
R_DC = 1e11                         # ohm across each Ci (DC operating point only)

_S = specs.load()


def caps_ff() -> dict:
    """Loop caps per side [fF] from specs.yaml (and the explicit summing-node parasitics)."""
    k = _S["ota2.scale"]
    cp1 = _S["loop.cp_ff"] - _S["ota1.cin_ff_max"]
    return dict(cs1=_S["loop.cs_ff"], ci1=_S["loop.ci_ff"], cd1=_S["loop.cdac_ff"],
                cs2=_S["loop.cs2_ff"], ci2=_S["loop.ci2_ff"], cd2=_S["loop.cdac2_ff"],
                cp1=cp1, cp2=cp1 * k,
                cc1=_S["cmfb.cc_ff"], ccs1=_S["cmfb.cs_ff"],
                cc2=_S["cmfb.cc_ff"] * k, ccs2=_S["cmfb.cs_ff"] * k)


def _rename(txt: str, old: str, new: str) -> str:
    return txt.replace(f".subckt {old} ", f".subckt {new} ").replace(f".ends {old}",
                                                                      f".ends {new}")


def blocks() -> str:
    """Every subckt dsm instantiates (Tasks 6-7), OTA2 / CMFB2 renamed."""
    c = caps_ff()
    return "".join([ota.netlist(chop=CHOP), clockgen.chopgen_netlist() if CHOP else "", _rename(ota.netlist(_S["ota2.scale"]), ota.NAME, OTA2),
                    cmfb.netlist(c["cc1"], c["ccs1"]),
                    _rename(cmfb.netlist(c["cc2"], c["ccs2"]), cmfb.NAME, CMFB2),
                    comparator.netlist(), switches.netlist(), clockgen.netlist()])


def _tg(name, a, b, ph, cell="tg"):
    return f"X{name} {a} {b} {ph} {ph}b vdd vss {cell}"


def _integrator(k, inp, inn, osum, ota_name, cmfb_name, ibias, c):
    """One FD SC integrator (k = 1 / 2), inputs sampled from inp / inn."""
    cs, ci, cd, cp = c[f"cs{k}"], c[f"ci{k}"], c[f"cd{k}"], c[f"cp{k}"]
    L = [f"* ---- int{k}"]
    for x, vin, ref_on_selp, ref_on_seln in (("p", inp, "vrefp", "vrefn"),
                                            ("n", inn, "vrefn", "vrefp")):
        a, b, d, s, o = f"a{k}{x}", f"b{k}{x}", f"d{k}{x}", f"s{k}{x}", f"o{k}{x}"
        L += [f"Cs{k}{x} {a} {b} {cs}f", f"Cd{k}{x} {d} {b} {cd}f",
              f"Ci{k}{x} {s} {o} {ci}f", f"Rdc{k}{x} {s} {o} {R_DC:g}",
              f"Cp{k}{x} {s} vss {cp:.6g}f",
              _tg(f"Sin{k}{x}", a, vin, "p1d"),
              _tg(f"Sdr{k}{x}", d, "vcm", "p1d"),
              _tg(f"Sbv{k}{x}", b, "vcm", "p1", "tg_s" if k == 1 else "tg"),
              _tg(f"Sbs{k}{x}", b, s, "p2"),
              f"XSdp{k}{x} {d} {ref_on_selp} selp selpb vdd vss tg",
              f"XSdn{k}{x} {d} {ref_on_seln} seln selnb vdd vss tg"]
    L += [_tg(f"Ssh{k}", f"a{k}p", f"a{k}n", "p2d"),
          # OTA: s{k}n = inp, s{k}p = inn (inp up -> outp up; Ci{k}p s{k}p - o{k}p)
          f"XO{k} vdd vss s{k}n s{k}p o{k}p o{k}n ctl{k} {ibias} "
          + ("cha chab chb chbb " if CHOP and k == 1 else "") + ota_name,
          f"XC{k} o{k}p o{k}n vcm {ibias} ctl{k} p1 p2 p1b p2b vdd vss {cmfb_name}"]
    return L


def netlist(clocks: str = "clkgen") -> str:
    """Every block subckt plus `.subckt dsm` (PORTS, + PHASE_PORTS for clocks="ideal").
    Needs INCLUDE in the deck."""
    if clocks not in ("clkgen", "ideal"):
        raise ValueError(f"clocks {clocks!r} (want 'clkgen' or 'ideal')")
    c = caps_ff()
    ports = PORTS + (PHASE_PORTS if clocks == "ideal" else ())
    L = [blocks(), f".subckt {NAME} " + " ".join(ports)]
    if clocks == "clkgen":
        L.append("XG vdd vss mod_clk " + " ".join(PHASE_PORTS) + " clkgen")
    if CHOP:
        L.append(f"XH vdd vss p2b cha chab chb chbb {clockgen.CHOPGEN}")
    L += _integrator(1, "vinp", "vinn", "s1", ota.NAME, cmfb.NAME, "ibias", c)
    L += _integrator(2, "o1p", "o1n", "s2", OTA2, CMFB2, "ibias2", c)
    L += ["* ---- quantizer and DAC select",
          "XQ vdd vss o2p o2n cmp_clk bit qb cmp",
          f"Cqb qb vss {_S['comparator.load_ff']}f",
          "XDS fb p2d selp selpb seln selnb vdd vss dacsel",
          f".ends {NAME}"]
    return "\n".join(L) + "\n"
