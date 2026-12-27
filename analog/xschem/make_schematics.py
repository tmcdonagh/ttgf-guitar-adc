# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""Plan 2 Task 14: xschem schematics of every analog block, made from the blocks' netlist().

  .venv/bin/python analog/xschem/make_schematics.py            writes *.sch, *.sym and png/*.png
  .venv/bin/python analog/xschem/make_schematics.py --no-png   without the pictures
  cd analog/xschem && ../../scripts/tooling/iic.sh xschem dsm.sch    opens one in the GUI

The files are generated: change a size in analog/blocks/, a position in the tables below."""
import functools
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ANALOG = os.path.dirname(HERE)
sys.path[:0] = [HERE, os.path.join(ANALOG, "blocks"), os.path.join(ANALOG, "sim"), ANALOG]
from PIL import Image, ImageChops  # noqa: E402

import bias  # noqa: E402
import clockgen  # noqa: E402
import inbuf  # noqa: E402
import modulator  # noqa: E402
import ota  # noqa: E402
import probebuf  # noqa: E402
import refs  # noqa: E402
from schem import Schematic, Symbol  # noqa: E402

STD = "gf180mcu_fd_sc_mcu7t5v0__"


@functools.lru_cache(None)
def subckts():
    """{cell: .subckt text} of every block, sub-blocks first"""
    text = "\n".join([modulator.netlist(), clockgen.netlist(), refs.netlist(), bias.netlist(), inbuf.netlist(),
                      probebuf.netlist()])
    out = {}
    for m in re.finditer(r"^\.subckt (\S+).*?^\.ends[^\n]*\n", text, re.M | re.S):
        assert out.get(m[1], m[0]) == m[0], f"two different {m[1]}"
        out[m[1]] = m[0]
    return out


# ---------------------------------------------------------------- symbols
OUTPUTS = {  # vdd and vss are inout, every other port is an input
    "ota_fc": "outp outn", "ota_fc2": "outp outn", "sc_cmfb": "ctl", "sc_cmfb2": "ctl", "cmp": "q qb", "tg": "b", "tg_s": "b",
    "dacsel": "selp selpb seln selnb", "clkgen": "p1 p1d p2 p2d p1b p1db p2b p2db cmp_clk", "dsm": "bit",
    "chopgen": "cha chab chb chbb",
    "refs_cdiff": "", "refs_cvcm": "", "refs": "vrefp vcm vrefn", "inbuf": "out", "inmux": "out", "probebuf": "out",
    "bias": "ibn_ota1 ibn_ota2 ibn_inbuf ibn_probebuf"}


def triangle(bubble):
    return [[(-20, -20), (-20, 20), (16, 0), (-20, -20)], [(-40, 0), (-20, 0)],
            [(24 if bubble else 16, 0), (40, 0)]] + ([[(16, 0), (20, -4), (24, 0), (20, 4), (16, 0)]] if bubble else [])


def gate(kind):
    x = 20
    body = [(-20, -30), (4, -30), (14, -22), (x, -10), (x, 10), (14, 22), (4, 30), (-20, 30)]
    if kind == "nand2":
        body += [(-20, -30)]
    else:
        body = [(-24, -30), (-4, -30), (10, -20), (x, 0), (10, 20), (-4, 30), (-24, 30), (-18, 12), (-18, -12), (-24, -30)]
    return [body, [(-40, -20), (-20, -20)], [(-40, 20), (-20, 20)],
            [(x, 0), (x + 4, -4), (x + 8, 0), (x + 4, 4), (x, 0)], [(x + 8, 0), (40, 0)]]


def std_symbol(model):
    kind = model[len(STD):].rsplit("_", 1)[0]
    sup = dict(hidden=["vdd", "vdd", "vss", "vss"], kind="primitive")
    if kind in ("nand2", "nor2"):
        return Symbol(model, [("a1", -40, -20), ("a2", -40, 20), ("z", 40, 0)], (-20, -30, 28, 30), gate(kind),
                      text=(0, -42), **sup)
    if kind == "dffq":
        return Symbol(model, [("d", -50, -20), ("clk", -50, 20), ("q", 50, -20)], (-30, -40, 30, 40), **sup)
    return Symbol(model, [("i", -40, 0), ("z", 40, 0)], (-20, -20, 24, 20), triangle("inv" in kind), text=(0, -32), **sup)


def ota_symbol(name, chop=()):
    return Symbol(name, [("vdd", -30, -80), ("vss", -30, 80), ("inp", -80, 40), ("inn", -80, -40), ("outp", 80, -40),
                         ("outn", 80, 40), ("cmfb_ctl", 40, 80), ("ibias", 0, 80)]
                  + [(n, -10 + 20 * i, -80) for i, n in enumerate(chop)], (-60, -60, 60, 60),
                  labels={"cmfb_ctl": "ctl"})


def cmfb_symbol(name):
    return Symbol(name, [("outp", 140, -20), ("outn", 140, 20), ("vcm", -140, -20), ("vbias_ref", -140, 20), ("ctl", 0, -60),
                         ("phi1", -80, 60), ("phi2", -30, 60), ("phi1b", 20, 60), ("phi2b", 70, 60), ("vdd", 60, -60),
                         ("vss", 110, 60)], (-120, -40, 120, 40))


TG_ART = [[(-40, 0), (-20, 0)], [(20, 0), (40, 0)], [(-20, -15), (-20, 15), (20, -15), (20, 15), (-20, -15)],
          [(0, 0), (0, 30)], [(0, -8), (0, 0)], [(0, -8), (-4, -12), (0, -16), (4, -12), (0, -8)],
          [(0, -16), (0, -30)]]


def symbols():
    out = [
        Symbol("tg", [("a", -40, 0), ("b", 40, 0), ("en", 0, 30), ("enb", 0, -30)], (-20, -20, 20, 20),
               TG_ART, hidden=["vdd", "vss"], text=(44, 18)),
        Symbol("tg_s", [("a", -40, 0), ("b", 40, 0), ("en", 0, 30), ("enb", 0, -30)], (-20, -20, 20, 20),
               TG_ART, hidden=["vdd", "vss"], text=(44, 18)),
        Symbol("dacsel", [("fb", -100, -20), ("ph", -100, 20), ("selp", 100, -30), ("selpb", 100, -10),
                          ("seln", 100, 10), ("selnb", 100, 30)], (-80, -45, 80, 45), hidden=["vdd", "vss"]),
        Symbol("cmp", [("vdd", 0, -80), ("vss", 0, 80), ("inp", -80, -40), ("inn", -80, 40), ("clk", -80, 0),
                       ("q", 80, -20), ("qb", 80, 20)], (-60, -60, 60, 60)),
        Symbol("clkgen", [("vdd", 0, -120), ("vss", 0, 120), ("mod_clk", -120, 0)]
               + [(n, 120, -80 + 20 * i) for i, n in
                  enumerate(("p1", "p1d", "p2", "p2d", "p1b", "p1db", "p2b", "p2db", "cmp_clk"))], (-100, -100, 100, 100)),
        Symbol("chopgen", [("vdd", 0, -70), ("vss", 0, 70), ("p2b", -80, 0)]
               + [(n, 80, -30 + 20 * i) for i, n in enumerate(ota.CHOP_PORTS)], (-60, -50, 60, 50)),
        Symbol("refs_cdiff", [("p", 0, -50), ("n", 0, 50), ("vss", -80, 0)], (-60, -30, 60, 30)),
        Symbol("refs_cvcm", [("v", 0, -50), ("vss", 0, 50)], (-60, -30, 60, 30)),
        ota_symbol("ota_fc", ota.CHOP_PORTS), ota_symbol("ota_fc2"), cmfb_symbol("sc_cmfb"), cmfb_symbol("sc_cmfb2"),
    ]
    used = sorted({t for s in subckts().values() for t in s.split() if t.startswith(STD)})
    for s in out:
        s.outputs = OUTPUTS[s.name].split()
        assert [p for p, _, _ in s.pins] + s.hidden == subckts()[s.name].split("\n")[0].split()[2:], s.name
    return {s.name: s for s in out + [std_symbol(m) for m in used]}


TAPS = {
    "vdd_tap": ["L 4 0 -10 0 0 {}", "L 4 -10 -10 10 -10 {}", "T {@lab} 0 -17 0 0 0.2 0.2 {hcenter=true vcenter=true}"],
    "bulk": ["T {@lab} 5 -5 0 0 0.15 0.15 {vcenter=true}"],
    "vss_tap": ["L 4 0 0 0 8 {}", "L 4 -10 8 10 8 {}", "L 4 -6 12 6 12 {}", "L 4 -2 16 2 16 {}"],
}


def write_taps():
    for name, art in TAPS.items():
        head = ["v {xschem version=3.4.5 file_version=1.2}", "G {}",
                f'K {{type=label\nformat="*.alias @lab"\ntemplate="name=p1 lab=xxx"}}', "V {}", "S {}", "E {}"]
        with open(os.path.join(HERE, name + ".sym"), "w") as f:
            f.write("\n".join(head + art + ["B 5 -2.5 -2.5 2.5 2.5 {name=p dir=inout}"]) + "\n")


# ---------------------------------------------------------------- placement: device: (x, y[, rot[, flip]])
def pair(n, p, x, y, drain_up):
    """transmission gate: NMOS left, PMOS right, gates towards each other, both drains up or down"""
    return {n: (x - 100, y, *((0, 1) if drain_up else (2, 0))), p: (x + 100, y, *((2, 1) if drain_up else (0, 0)))}


OTA = dict(
    place={
        "XPD": (0, 0), "XPL1": (200, 0), "XNB": (200, 440), "XPL2": (400, 0), "XNC": (400, 440), "XPC": (600, 0),
        "XNL3": (600, 440), "XPT": (880, 0), "XP1": (750, 140), "XP2": (1010, 140, 0, 1),
        "XP5a": (1220, 0), "XP5b": (1440, 0), "XP7": (1330, 130), "XN3": (1330, 310), "XN1": (1330, 440),
        "XP6a": (1660, 0), "XP6b": (1880, 0), "XP8": (1770, 130), "XN4": (1770, 310), "XN2": (1770, 440)},
    reach=240, reaches={"vbn": 400, "vcn": 400, "vcp": 400, "ibias": 60, "f1": 120, "f2": 120},
    notes=[(0, 520, "bias input and legs: vbn, vcn, vcp"), (760, 520, "tail and input pair"),
           (1260, 520, "folded cascode, outn"), (1700, 520, "folded cascode, outp")])

# OTA1: the choppers sit between each pair of sources and its cascodes
OTA_CHOP = dict(
    place={d: at for d, at in OTA["place"].items() if d[2:3] not in "5678" and d[:3] not in ("XN1", "XN2", "XN3", "XN4")}
    | {"XP5a": (1500, 0), "XP5b": (1740, 0), "XP6a": (1980, 0), "XP6b": (2220, 0),
       "XCT1": (1500, 130), "XCT4": (1740, 130), "XCT3": (1980, 130), "XCT2": (2220, 130),
       "XP7": (1620, 260), "XP8": (2100, 260), "XN3": (1620, 420), "XN4": (2100, 420),
       "XCF1": (1500, 550), "XCF4": (1740, 550), "XCF3": (1980, 550), "XCF2": (2220, 550),
       "XN1": (1620, 680), "XN2": (2100, 680)}
    | {f"XC{t}{i}": (760 + 160 * (i - 1), y) for t, y in (("I", 320), ("J", 440)) for i in (1, 2, 3, 4)},
    reach=240, reaches={"vbn": 400, "vcn": 400, "vcp": 400, "ibias": 60, "f1": 120, "f2": 120, "inp": 0, "inn": 0,
                        "gp": 60, "gn": 60, "cha": 0, "chb": 0, "chab": 0, "chbb": 0},
    notes=[(0, 520, "bias input and legs: vbn, vcn, vcp"), (760, 200, "tail and input pair"),
           (720, 520, "input chopper (parked: gp = inp, gn = inn)"),
           (1460, 780, "folded cascode, a chopper between the sources and the cascodes")])

CMFB = dict(
    place={f"CC{k}": (320, y + 270, 3) for k, y in (("p", 0), ("n", 480))}
    | {f"CS{k}": (320, y + 90, 3) for k, y in (("p", 0), ("n", 480))}
    | {d: at for i, k in enumerate("abcd")
       for d, at in (pair(f"XS2{k}n", f"XS2{k}p", 640 * (i % 2), 480 * (i // 2), False)
                     | pair(f"XS1{k}n", f"XS1{k}p", 640 * (i % 2), 480 * (i // 2) + 180, True)).items()},
    reach=260, reaches={n: 60 for n in ("phi1", "phi2", "phi1b", "phi2b")},
    notes=[(230, -20, "phi2: refresh CS"), (230, 170, "phi1: share with CC")])

BUF_EN = {"XIEP": (0, 0), "XIEN": (0, 300), "XSB": (200, 0), "XSU": (400, 0), "XPD": (580, 0), "XPL1": (780, 0),
          "XNB": (780, 300), "XSN": (940, 300), "XPL2": (1120, 0), "XNVC": (1120, 300)}

PLACE = {
    "ota_fc": OTA_CHOP, "ota_fc2": OTA, "sc_cmfb": CMFB, "sc_cmfb2": CMFB,
    "tg_s": dict(place=pair("XN", "XP", 0, 0, True), ports={"a": (-200, -30), "b": (200, 30)}),
    "tg": dict(place=pair("XN", "XP", 0, 0, True), ports={"a": (-200, -30), "b": (200, 30)}),
    "cmp": dict(
        place={"XMR2": (-120, 0), "XMR0": (60, 0), "XM5": (260, 0), "XM6": (520, 0, 0, 1), "XMR1": (720, 0, 0, 1),
               "XMR3": (900, 0, 0, 1), "XM3": (260, 160), "XM4": (520, 160, 0, 1), "XM1": (260, 290),
               "XM2": (520, 290, 0, 1), "XMT": (370, 410),
               "XMISp": (1120, 60), "XMISn": (1120, 220), "XMIRp": (1300, 60), "XMIRn": (1300, 220),
               "XMNQp1": (1540, 0), "XMNQp2": (1540, 100), "XMNQa": (1480, 260), "XMNQb": (1660, 260),
               "XMNBp1": (1920, 0), "XMNBp2": (1920, 100), "XMNBa": (1860, 260), "XMNBb": (2040, 260)},
        reach=200,
        notes=[(-120, 490, "StrongARM: reset to vdd while clk is low"), (1080, 330, "inverters"),
               (1480, 360, "NOR latch: q, qb hold during reset")]),
    "dacsel": dict(
        place={"Xbf": (0, 0), "Xif": (0, 200), "Xnp": (220, -20), "Xnn": (220, 180), "Xip": (400, -20), "Xin": (400, 180)},
        reach=200, reaches={"ph": 0}),
    "clkgen": dict(
        place={"Xip": (-560, 200), "Xin0": (-400, 200), "Xin1": (-220, 200), "Xia": (-40, 200), "Xib": (150, 100), "Xn1": (320, 120), "Xn2": (320, 520),
               "Xcc": (820, 0), **{f"X{n}{k}": (x, y + 120 + 400 * (k[0] == "2")) for k in ("1", "2")
                                   for n, x, y in (("buf", 1120, 0), ("pre", 1300, 0), ("dp", 1480, 0), ("dn", 1480, -80))},
               **{f"X{n}{k}d": (x, y + 120 + 400 * (k[0] == "2")) for k in ("1", "2")
                  for n, x, y in (("buf", 1120, 170), ("pre", 1300, 170), ("dp", 1480, 170), ("dn", 1480, 90))},
               **{f"X{n}{k}{s}": (x, y + 120 + 400 * (k == "2") + 170 * (s == "d")) for k in ("1", "2") for s in ("", "d")
                  for n, x, y in (("ka", 1700, 0), ("kb", 1880, 0))},
               "Xno10": (460, 120), "Xno11": (580, 120), "Xno12": (700, 120), "Xad10": (820, 290), "Xad11": (970, 290),
               "Xno20": (460, 520), "Xno21": (580, 520), "Xno22": (700, 520), "Xad20": (820, 690), "Xad21": (970, 690)},
        reach=330, reaches={"p1d": 60, "p2d": 60},
        notes=[(440, 200, "non-overlap delay"), (800, 350, "advance delay: p1 before p1d"),
               (1060, -40, "drivers"),
               (1660, -60, "cross-coupled pairs"),
               (-580, 260, "input delay: away from the clk edge")]),
    "chopgen": dict(
        place={"Xff": (0, 0), "Xiq": (0, 140), "Xna": (220, 0), "Xnb": (220, 200), "Xba": (380, 0), "Xbb": (380, 200),
               "Xia": (540, 60), "Xib": (540, 260)},
        reach=200, notes=[(-60, 260, "p2b / 2"), (160, 320, "cha and chb never overlap")]),
    "bias": dict(
        place={"XS1": (-240, 0), "XS2": (-240, 300), "XS3": (-40, 160), "XP1": (200, 0, 0, 1), "XP2": (400, 0),
               "XN1": (200, 300, 0, 1), "XN2": (400, 300), "XR": (420, 380), "XRP": (420, 460), "XP3": (640, 0),
               "XN3": (640, 300, 0, 1), "XO_ibn_ota1": (840, 300), "XO_ibn_ota2": (1080, 300), "XO_ibn_inbuf": (1320, 300),
               "XO_ibn_probebuf": (1560, 300)},
        reach=300, notes=[(-280, 560, "startup"), (160, 560, "beta multiplier"), (600, 560, "10 uA reference"),
                          (820, 560, "sink outputs: 80, 20, 100, 300 uA")]),
    "refs_cdiff": dict(place={"XC": (0, 0)}, notes=[(-60, 80, "gate p, drain = source = n")], reach=100),
    "refs_cvcm": dict(place={"XC": (0, 0)}, notes=[(-60, 80, "gate v, the rest vss")], reach=100),
    "refs": dict(
        place={**{f"XR{i}": (240 * (i // 11), 100 * (i % 11)) for i in range(22)},
               **{f"XD{i}": (600, 100 * i) for i in range(8)},
               "XRPADL": (800, 360), "XRPADV": (800, 460, 0, 0), "XCD": (1000, 100), "XCV": (1000, 400)},
        reach=60, notes=[(-60, -100, "ladder 3:8:8:3"), (560, -100, "VCM divider"), (900, 0, "MOS decoupling")]),
    "inbuf": dict(
        place={**BUF_EN, "XRV": (1320, 0), "XPVC": (1300, 80), "XNL3": (1300, 300), "XPDF": (1500, 0), "XSF": (1680, 0),
               "XNL5": (1500, 300), "XPL4": (1860, 0), "XNVS": (1860, 300), "XRVS": (1880, 390),
               "XN1": (20, 850), "XN2": (240, 850, 0, 1), "XNT": (110, 980),
               "XPT": (530, 620), "XP1": (440, 750), "XP2": (660, 750, 0, 1), "XPS": (840, 750),
               "XPF1": (1100, 620), "XPF2": (1320, 620), "XPC1": (1100, 730), "XPC2": (1320, 730),
               "XNC1": (1100, 870), "XNC2": (1320, 870), "XNF1": (1100, 980), "XNF2": (1320, 980),
               "XRN1": (1120, 1060), "XRN2": (1340, 1060),
               "XSX": (1560, 980), "XPO": (1860, 620), "XNO": (1860, 980), "CC": (1720, 800),
               "XRSN": (2160, 760), "XCSN": (2140, 900)},
        reach=200, reaches={"vbn": 260, "vcn": 260, "vcp": 260, "vs": 260, "out": 360, "pf": 260, "pb": 200},
        notes=[(-20, 400, "enable"), (200, 100, "bias switch"), (740, 400, "bias legs: vbn, vcn, vcp, pf, vs"),
               (0, 1100, "native NMOS input pair"), (420, 860, "PMOS input pair (bottom of the range)"),
               (1080, 1150, "folded cascode, x1 = diode side"), (1800, 1100, "output stage, Miller cap"),
               (2100, 1100, "snubber")]),
    "inmux": dict(
        place={"XIP": (0, 0), "XIN": (0, 160), **pair("XBN", "XBP", 420, 80, False), **pair("XEN", "XEP", 940, 80, False)},
        reach=300, reaches={"sel": 200, "selb": 180},
        notes=[(360, 180, "sel = 0: buffer"), (880, 180, "sel = 1: direct input")]),
    "probebuf": dict(
        place={**BUF_EN, "XPVC": (1300, 0), "XNL3": (1300, 300),
               **pair("XTN", "XTP", 40, 800, False), "XGD": (140, 950),
               "XN1": (400, 850), "XN2": (640, 850, 0, 1), "XNT": (500, 980),
               "XSX1": (820, 620), "XPF1": (1000, 620), "XPF2": (1220, 620), "XPC1": (1000, 730), "XPC2": (1220, 730),
               "XNC1": (1000, 870), "XNC2": (1220, 870), "XNS1": (1000, 980), "XNS2": (1220, 980),
               "XSX2": (1420, 620), "XPO": (1660, 620), "XNO": (1660, 980), "CC": (1540, 800)},
        reach=200, reaches={"vbn": 260, "vcn": 260, "vcp": 260, "out": 360, "in": 260, "g": 260},
        notes=[(-20, 400, "enable"), (740, 400, "bias legs: vbn, vcn, vcp"), (-20, 1080, "input switch"),
               (400, 1080, "native input pair"), (980, 1080, "folded cascode"), (1620, 1080, "output to ua[3]")]),
}


def dsm_place():
    out = {}
    for k, ox in (("1", 0), ("2", 1060)):
        for s, y, up in (("p", lambda v: v, 1), ("n", lambda v: 900 - v, 3)):
            out.update({
                f"XSin{k}{s}": (ox, y(0), 0, 1), f"Cs{k}{s}": (ox + 160, y(0), 3), f"XSbv{k}{s}": (ox + 230, y(90), up),
                f"XSbs{k}{s}": (ox + 330, y(0)), f"Cd{k}{s}": (ox + 160, y(200), 3),
                f"XSdr{k}{s}": (ox, y(200), 0, 1), f"XSdp{k}{s}": (ox, y(290), 0, 1), f"XSdn{k}{s}": (ox, y(380), 0, 1),
                f"Cp{k}{s}": (ox + 440, y(110) + 0, 0), f"Ci{k}{s}": (ox + 620, y(220), 3), f"Rdc{k}{s}": (ox + 620, y(140), 3)})
        out[f"XSsh{k}"] = (ox - 200, 450, 1)
        out[f"XO{k}"] = (ox + 620, 450)
        out[f"XC{k}"] = (ox + 620, 1030)
    return {**out, "XG": (0, 1180), "XH": (420, 1180), "XQ": (2020, 450), "Cqb": (2160, 540), "XDS": (2020, 800)}


PLACE["dsm"] = dict(
    place=dsm_place(), reach=520,
    reaches={"a1p": 110, "a1n": 110, "a2p": 110, "a2n": 110, "o1p": 330, "o1n": 330, "o2p": 330, "o2n": 330, "vcm": 0,
             "bit": 0, "fb": 0, "ibias": 0, "ibias2": 0, "ctl1": 0, "ctl2": 0, "cmp_clk": 0,
             **{n: 0 for n in "p1 p2 p1d p2d p1b p2b p1db p2db selp selpb seln selnb vrefp vrefn vinp vinn".split()}},
    notes=[(0, -110, "integrator 1 (gain 1/4)"), (1060, -110, "integrator 2"), (1960, 300, "1-bit quantizer"),
           (1920, 720, "DAC select"), (-100, 1330, "clock phases"), (360, 1330, "chopper clock of OTA1")])

TITLES = {
    "ota_fc": "OTA1: folded cascode, chopped", "ota_fc2": "OTA2: OTA1 x 0.25", "sc_cmfb": "switched-capacitor CMFB of OTA1",
    "sc_cmfb2": "switched-capacitor CMFB of OTA2", "cmp": "comparator", "tg": "transmission gate", "tg_s": "transmission gate, half size (Sbv1)",
    "dacsel": "feedback DAC select logic", "clkgen": "non-overlapping clock phases",
    "chopgen": "chopper clock of OTA1", "dsm": "delta-sigma modulator",
    "refs_cdiff": "VREFP-VREFN decoupling", "refs_cvcm": "VCM decoupling", "refs": "reference ladder",
    "bias": "bias generator", "inbuf": "guitar input buffer", "inmux": "input bypass mux",
    "probebuf": "probe buffer"}


def generate():
    syms = symbols()
    for s in syms.values():
        s.write(HERE)
    write_taps()
    for cell, text in subckts().items():
        sch = Schematic(text, symbols=syms, title=f"{cell}: {TITLES[cell]}", outputs=OUTPUTS[cell].split(),
                        **PLACE[cell])
        with open(os.path.join(HERE, f"{cell}.sch"), "w") as f:
            f.write(sch.text())
        yield cell


def pictures(cells):
    os.makedirs(os.path.join(HERE, "png"), exist_ok=True)
    tcl = []
    for c in cells:
        tcl += [f"xschem load {HERE}/{c}.sch", "xschem zoom_full", f"xschem print png {HERE}/png/{c}.png 2800 1800"]
    script = os.path.join(HERE, "png", "print.tcl")
    with open(script, "w") as f:
        f.write("if {[catch {\n" + "\n".join(tcl) + "\n} err]} {puts stderr $err; exit 1}\nexit 0\n")
    cmd = f"timeout 60 xvfb-run -a -s '-screen 0 1600x1000x24' xschem -r --command 'source {script}' {cells[0]}.sch"
    r = subprocess.run([os.path.join(ANALOG, "..", "scripts", "tooling", "iic.sh"), "bash", "-c", cmd], cwd=HERE,
                       stdin=subprocess.DEVNULL, capture_output=True, text=True)
    os.remove(script)
    missing = [c for c in cells if not os.path.exists(os.path.join(HERE, "png", f"{c}.png"))]
    assert r.returncode == 0 and not missing, f"{missing}\n{r.stdout[-2000:]}{r.stderr[-2000:]}"
    for c in cells:                 # cut the empty margins
        path = os.path.join(HERE, "png", f"{c}.png")
        im = Image.open(path).convert("RGB")
        x0, y0, x1, y1 = ImageChops.difference(im, Image.new("RGB", im.size, im.getpixel((0, 0)))).getbbox()
        im.crop((max(0, x0 - 30), max(0, y0 - 30), min(im.width, x1 + 30), min(im.height, y1 + 30))).save(path, optimize=True)


if __name__ == "__main__":
    cells = list(generate())
    if "--no-png" not in sys.argv:
        pictures(cells)
    print("wrote", *cells)
