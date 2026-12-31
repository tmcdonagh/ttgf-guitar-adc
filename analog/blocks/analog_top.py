# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""The analog macro `adc_analog` (Plan 3 Task 1): every block of the guitar ADC, wired.

    import analog_top
    deck = analog_top.INCLUDE + analog_top.netlist("sim")     # .subckt adc_analog <PORTS>
    reference = analog_top.netlist("lvs")                     # for scripts/lvs_block.sh

instances() is the only place this wiring is written: both netlists, the floorplan and the
router read it. Its cells are the drawn ones, so the loop appears as capacitor arrays and
switch banks, not as modulator.py's `dsm`; the net names are modulator.py's (a1p, b1p, d1p,
s1p, o1p, ctl1, p1 ... with k = 1 / 2 and the side p / n).

Signal path: ua0 (guitar) -> esdin (protection) -> ua0i -> inbuf -> inmux -> vinp. The modulator's other input is vcm.
ua1 replaces the buffer when sel_ext = 1. ua2 is the 1 uF pad of the mid-rail reference.
ua3 shows o1p while probe_en = 1. The input buffer is always on; its gain_sel pin does
nothing (ruling R26) and is grounded.

Views:
- "sim": ideal capacitors plus the loop's explicit summing-node parasitics and the 100 Gohm
  that give it an operating point (modulator.py), and the load that balances `qb`.
- "lvs": the arrays as MOM unit cells, and the PDK's std cell subcircuits.
"""
from __future__ import annotations

import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ANALOG = os.path.dirname(HERE)
sys.path[:0] = [HERE, ANALOG, os.path.join(ANALOG, "layout")]
import bias  # noqa: E402
import buf_layout  # noqa: E402
import clockgen  # noqa: E402
import clockgen_layout  # noqa: E402
import cmfb  # noqa: E402
import cmfb_layout  # noqa: E402
import comparator  # noqa: E402
import decap_layout  # noqa: E402
import esd  # noqa: E402
import inbuf  # noqa: E402
import modulator  # noqa: E402
import momcap  # noqa: E402
import ota  # noqa: E402
import probebuf  # noqa: E402
import refs  # noqa: E402
import specs  # noqa: E402
import stdcells  # noqa: E402
import switches  # noqa: E402
import switches_layout  # noqa: E402

NAME = "adc_analog"
PORTS = ("VDPWR", "VGND", "ua0", "ua1", "ua2", "ua3", "sel_ext", "probe_en", "mod_clk",
         "adc_fb", "adc_bit")
INCLUDE = clockgen.INCLUDE + "\n"
VDD, VSS = "VDPWR", "VGND"
INT1, INT2, CDAC2 = "momcap_int1", "momcap_int2", "momcap_cdac2"

_S = specs.load()
DECAPS = ((21, 1), (21, 1), (5, 2), (2, 2))    # (columns, rows): the supply
                                 # decap in pieces that fill the floorplan's gaps


def instances() -> dict[str, tuple[str, dict[str, str]]]:
    """{instance: (drawn cell, {pin: net})}."""
    out = {}

    def put(name, cell, ports, **nets):
        rails = {"vdd": VDD, "vss": VSS, "dum": VSS}
        out[name] = (cell, {p: nets.get(p, rails.get(p, p)) for p in ports})

    put("XREF", refs.NAME, refs.PORTS, vcm_pad="ua2")
    put("XB", bias.NAME, bias.PORTS)
    put("XESD", esd.NAME, esd.PORTS, pad="ua0", **{"in": "ua0i"})
    put("XIN", inbuf.NAME, inbuf.PORTS, **{"in": "ua0i"}, out="buf", en=VDD, gain_sel=VSS,
        ibias="ibn_inbuf")
    put("XMX", inbuf.MUX, inbuf.MUX_PORTS, ext="ua1", sel="sel_ext", out="vinp")
    put("XP", probebuf.NAME, probebuf.PORTS, **{"in": "o1p"}, out="ua3", en="probe_en",
        ibias="ibn_probebuf")
    put("XG", clockgen.NAME, clockgen.PORTS)
    put("XH", clockgen.CHOPGEN, clockgen.CHOPGEN_PORTS)
    for k, ib, amp, cm in ((1, "ibn_ota1", ota.NAME, cmfb.NAME),
                           (2, "ibn_ota2", modulator.OTA2, modulator.CMFB2)):
        # s{k}p is the amplifier's inverting input (modulator.py)
        put(f"XO{k}", amp, ota.PORTS + (ota.CHOP_PORTS if k == 1 else ()), inp=f"s{k}n", inn=f"s{k}p", outp=f"o{k}p", outn=f"o{k}n",
            cmfb_ctl=f"ctl{k}", ibias=ib)
        put(f"XC{k}", cm, cmfb.PORTS, outp=f"o{k}p", outn=f"o{k}n", vbias_ref=ib, ctl=f"ctl{k}",
            phi1="p1", phi2="p2", phi1b="p1b", phi2b="p2b")
        put(f"XS{k}", f"swbank{k}", switches_layout.ports(k), vinn="vcm")
    for x in "pn":
        # plate b of every cap comes out on one side of the array: the summing nodes' side
        a = {f"{c}_{p}": f"{n}{{}}{x}" for c, nets in (("cs", "ab"), ("ci", "os"), ("cdac", "db"))
             for p, n in zip("ab", nets)}
        put(f"XA1{x}", INT1, ["dum", *a], **{p: n.format(1) for p, n in a.items()})
        b = {p.replace("_", "2_"): n.format(2) for p, n in a.items()}
        put(f"XA2{x}", INT2, ["dum", *(p for p in b if "cdac" not in p)], **b)
        put(f"XD2{x}", CDAC2, ["dum", "cdac2_a", "cdac2_b"], **b)
    put("XQ", comparator.NAME, comparator.PORTS, inp="o2p", inn="o2n", clk="cmp_clk",
        q="adc_bit")
    put("XDS", "dacsel", switches.DACSEL_PORTS, fb="adc_fb", ph="p2d")
    # config pins that reach only a small gate: diodes for the charge of the etching plasma
    put("XANT", clockgen.ANTENNA, ("a", "b", "vdd", "vss"), a="sel_ext", b="probe_en")
    for i, (cols, rows) in enumerate(DECAPS):
        put(f"XDEC{i}", f"decap_{cols}x{rows}", ("vdd", "vss"))
    return out


def _ports(text):
    return {t[1]: t[2:] for t in map(str.split, text.splitlines())
            if t and t[0].lower() == ".subckt"}


def _unique(text):
    """Keep the first definition of every subckt; two that differ are an error."""
    seen, out = {}, []
    for m in re.finditer(r"^\.subckt (\S+).*?^\.ends.*?$", text, re.S | re.M | re.I):
        if m[1] not in seen:
            seen[m[1]] = m[0]
            out.append(m[0])
        elif seen[m[1]] != m[0]:
            raise ValueError(f"two different subckts {m[1]}")
    return "\n".join(out) + "\n"


def strip_std_cells(text: str) -> str:
    """The netlist without the PDK's std cell subckts."""
    return re.sub(rf"^\.subckt {clockgen.PREFIX}.*?^\.ends.*?\n", "", text,
                  flags=re.S | re.M | re.I)


def _array(cell, caps):
    """Ideal stand-in of a capacitor array: caps = {name: fF}."""
    return "\n".join([f".subckt {cell} " + " ".join(["dum", *(f"{c}_{p}" for c in caps
                                                              for p in "ab")]),
                      *(f"C{c} {c}_a {c}_b {v}f" for c, v in caps.items()), f".ends {cell}", ""])


def _blocks(view):
    c, k = modulator.caps_ff(), _S["ota2.scale"]
    rename = modulator._rename
    txt = [refs.netlist(), bias.netlist(), esd.netlist(), comparator.netlist(),
           switches_layout.netlist(1), switches_layout.netlist(2), 
           *(decap_layout.tile_netlist(*d) for d in DECAPS),
           ota.netlist(chop=True), rename(ota.netlist(k), ota.NAME, modulator.OTA2)]
    if view == "sim":
        # the buffers as drawn: their wide devices in fingers (same total widths)
        txt += [*(buf_layout.CELLS[n]["source"]() for n in (inbuf.NAME, inbuf.MUX, probebuf.NAME)),
                clockgen.netlist(), clockgen.chopgen_netlist(), switches.netlist(), clockgen.antenna_netlist(),
                cmfb.netlist(c["cc1"], c["ccs1"]),
                rename(cmfb.netlist(c["cc2"], c["ccs2"]), cmfb.NAME, modulator.CMFB2),
                _array(INT1, {"cs": c["cs1"], "ci": c["ci1"], "cdac": c["cd1"]}),
                _array(INT2, {"cs2": c["cs2"], "ci2": c["ci2"]}),
                _array(CDAC2, {"cdac2": c["cd2"]})]
    else:
        txt += [*(buf_layout.netlist(n) for n in (inbuf.NAME, inbuf.MUX, probebuf.NAME)),
                clockgen_layout.netlist("clkgen"), clockgen_layout.netlist(clockgen.CHOPGEN), clockgen_layout.netlist("dacsel"),
                clockgen_layout.netlist(clockgen.ANTENNA),
                cmfb_layout.netlist(1.0),
                rename(cmfb_layout.netlist(k), cmfb.NAME, modulator.CMFB2),
                momcap.netlist(momcap.INT1, INT1), momcap.netlist(momcap.INT2, INT2),
                momcap.netlist([["cdac2"]], CDAC2, unit_ff=momcap.CDAC2_FF)]
    return _unique("\n".join(txt))


def wired(caps: dict) -> str:
    """The "sim" view with the drawn wiring: caps = {frozenset((net, net)): fF} between named
    nets (analog_top_layout.net_caps()) replace the ideal arrays and assumed parasitics. The
    amplifiers' and buffers' internal nodes keep their schematic load."""
    left = {p: v for p, v in caps.items() if len(p) == 2 and v > 0}
    for k, cc in ((1, "cc1"), (2, "cc2")):         # the CMFB blocks bring these themselves
        for x in "pn":
            left[frozenset((f"o{k}{x}", f"ctl{k}"))] -= modulator.caps_ff()[cc]
    if min(left.values()) < -10:
        raise ValueError(f"CMFB capacitor smaller than drawn: {min(left, key=left.get)}")
    txt = re.sub(r"^C(cs|ci|cdac)\w* .*\n", "", netlist("sim"), flags=re.M)
    txt = re.sub(r"^Cp[12][pn] .*\n", "", txt, flags=re.M)
    lines = [f"Cw{i} {' '.join(sorted(p))} {v:.5g}f"
             for i, (p, v) in enumerate(sorted(left.items(), key=lambda q: sorted(q[0]))) if v > 0]
    return txt.replace(f".ends {NAME}\n", "\n".join(lines) + f"\n.ends {NAME}\n")


def netlist(view: str = "sim") -> str:
    """Every block and `.subckt adc_analog <PORTS>`; "sim" needs INCLUDE in the deck."""
    if view not in ("sim", "lvs"):
        raise ValueError(f"view {view!r} (want 'sim' or 'lvs')")
    txt = _blocks(view)
    ports = _ports(txt)
    L = [f".subckt {NAME} " + " ".join(PORTS)]
    for name, (cell, conn) in instances().items():
        if set(ports[cell]) != set(conn):
            raise ValueError(f"{name}: {cell} has ports {ports[cell]}, got {sorted(conn)}")
        L.append(" ".join([name, *(conn[p] for p in ports[cell]), cell]))
    if view == "sim":
        c = modulator.caps_ff()
        for k in (1, 2):
            for x in "pn":
                L += [f"Rdc{k}{x} s{k}{x} o{k}{x} {modulator.R_DC:g}",
                      f"Cp{k}{x} s{k}{x} {VSS} {c[f'cp{k}']:.6g}f"]
        L.append(f"Cqb qb {VSS} {_S['comparator.load_ff']}f")
    L.append(f".ends {NAME}")
    return txt + "\n".join(L) + "\n"
