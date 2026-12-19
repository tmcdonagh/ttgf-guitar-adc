# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""Layout of ota_fc (Plan 2 Task 11), OTA1 (scale 1) and OTA2 (scale 0.25).

    gds, cell = generate(1.0)                   # cell "ota_fc", ports labelled
    txt = pex_netlist(gds, cell)                # RC-extracted, same ports as ota.netlist()

Sizes, nets and unit counts are read from analog/blocks/ota.py's netlist, so the layout cannot
drift from the schematic. One band of blocks, left to right:
  sinks  XN1 / XN2 + XNB, XNL3    ncas  XN3 | XN4    nc  XNC         (P-substrate ring)
  pair   XP1 / XP2 (A A B B B B A A)                                (own Nwell on tail)
  pcas   XP7 | XP8   pc  XPC   psrc  XPD, XPT, XPL1/2   top  XP5 / XP6   (VDD Nwell ring)
placement() is the matching pattern. Wiring rules: analog/layout/lay.py.
"""
import os
import re
import subprocess
import sys

import gdstk

HERE = os.path.dirname(os.path.abspath(__file__))
ANALOG = os.path.dirname(HERE)
REPO = os.path.dirname(ANALOG)
sys.path[:0] = [p for p in (HERE, os.path.join(ANALOG, "blocks")) if p not in sys.path]
import ota  # noqa: E402
from lay import IMP_TAP, PITCH, RING, RING_GAP, Block, Layout, snap  # noqa: E402

OUT = os.path.join(REPO, "build", "layout")
EDGE = RING + RING_GAP + IMP_TAP             # device box to the outside of its ring
NW_SPACE, RING_SPACE, GAP = 1400, 400, 700   # between wells, ring implants, blocks
BUSES = ("vss", "outn", "vcn", "outp", "vbn", "f1", "vcp", "f2", "tail", "c1", "ibias", "c2",
         "vdd")                              # Metal4, bottom to top: DC nets between signals


def devices(scale):
    """name -> (d, g, s, w, l) in nm, from the schematic netlist."""
    out = {}
    for ln in ota.netlist(scale).splitlines():
        if ln.startswith("X"):
            t = ln.split()
            f = dict(x.split("=") for x in t if "=" in x)
            out[t[0]] = (t[1], t[2], t[3], *(snap(float(f[k][:-1]) * 1e3) for k in "wl"))
    return out


def _symmetric(nrow, ncol, half, n=2):
    """nrow x ncol slots filled from `half` in reading order, each entry also at its point
    mirror, so every device is centred; n columns per slot (a shared drain)."""
    flat = half + half[::-1]
    assert len(flat) == nrow * ncol
    return [[u for u in flat[r * ncol:(r + 1) * ncol] for _ in range(n)] for r in range(nrow)]


def placement(scale=1.0):
    """block -> rows (bottom first) of device names; None = empty slot."""
    if scale == 1.0:
        a, b, t, i = "XN1", "XN2", "XPT", "XPD"
        return {
            "sinks": _symmetric(7, 8, [a, b, a, b, b, a, b, a, b, a, b, a, a, b, a, b,
                                       a, b, a, "XNB", b, a, b, a, b, a, "XNL3", b]),
            "ncas": [["XN3"] * 4 + ["XN4"] * 4],
            "nc": [["XNC"]],
            "pair": [["XP1"] * 2 + ["XP2"] * 4 + ["XP1"] * 2],
            "pcas": [["XP7"] * 4 + ["XP8"] * 4],
            "pc": [["XPC"]],
            "psrc": _symmetric(4, 11, [t, i, t, i, t, "XPL1", t, i, t, i, t,
                                       i, t, t, i, t, "XPL2", t, i, t, t, i]),
            "top": [[d for c in range(7) for d in [f"XP{5 + (c + (r in (1, 2))) % 2}"
                                                  f"{'ab'[c % 2]}"] * 2] for r in range(4)],
        }
    if scale == 0.25:
        a, b, t, i = "XN1", "XN2", "XPT", "XPD"
        return {
            "sinks": [[a, b, a, b], [b, a, b, a], [a, b, "XNB", b], [b, a, a, b],
                      [a, "XNL3", b, a], [b, a, b, a], [a, b, a, b]],
            "ncas": [["XN3", "XN4"]],
            "nc": [["XNC"]],
            "pair": [["XP1", "XP2"]],
            "pcas": [["XP7", "XP8"]],
            "pc": [["XPC"]],
            "psrc": [[t, i, t, t, i, t], [i, t, "XPL1", i, t, i], [t, i, "XPL2", t, i, t],
                     [None, t, i, t, t, None]],
            "top": [["XP5b", "XP6a", "XP5a", "XP6b"], ["XP6b", "XP5a", "XP6a", "XP5b"],
                    ["XP5b", "XP6a", "XP5a", "XP6b"], [None, "XP5a", "XP6a", None]],
        }
    raise ValueError(f"no placement for scale {scale}")


def _blocks(scale):
    dev, pl = devices(scale), placement(scale)
    single = scale != 1.0                   # one unit per drain: cut after every even column
    cut = {k: [c for c in range(0, len(r[0]) - 1, 2)] if single else [] for k, r in pl.items()}
    if not single:
        cut["ncas"] = cut["pcas"] = [3]
    bars = {"pair": {"inp": "b", "inn": "t"}, "top": {"cmfb_ctl": "b", "ibias": "t"}}
    return {k: Block(r, dev, cut[k], bars.get(k), dummies=k in ("sinks", "pair", "psrc", "top"))
            for k, r in pl.items()}


def generate(scale=1.0):
    """Write the GDS; returns (path, "ota_fc")."""
    lay, B = Layout(ota.NAME), _blocks(scale)
    lo = min(b.lo for b in B.values())
    hi = max(b.hi for b in B.values())
    height = hi - lo
    # x positions: a block's slot holds its devices and its trunks
    x, at, box = 0, {}, {}
    for region, kind, names, gap in (("n", "n", ("sinks", "ncas", "nc"), RING_SPACE),
                                     ("tail", "p", ("pair",), NW_SPACE),
                                     ("p", "p", ("pcas", "pc", "psrc", "top"), 0)):
        x += EDGE
        start = x
        for i, k in enumerate(names):
            b = B[k]
            x += GAP if i else 0
            slot = max(b.w + 2 * b.pad, len(b.nets) * PITCH)
            at[k] = (snap(x + (slot - b.w) / 2), snap(lo + (height - (b.hi - b.lo)) / 2 - b.lo))
            x = snap(x + slot)
        box[region] = (kind, (start, lo, x, hi))
        x += EDGE + gap
    rings = {r: lay.ring(k, bx, None) for r, (k, bx) in box.items()}
    bottom = min(r[0][1] for r in rings.values())
    top = max(r[0][3] for r in rings.values())
    step = snap((height - 1000) / (len(BUSES) - 1))
    bus = {n: snap(lo + 500 + i * step) for i, n in enumerate(BUSES)}
    ends = {n: [] for n in BUSES}                          # Metal4 x positions per net
    edge = {"inp": top, "inn": top, "cmfb_ctl": top, "outp": bottom, "outn": bottom, "ibias": top}
    for k, b in B.items():
        x0, y0 = at[k]
        n = len(b.nets)
        space = max(PITCH, min(snap((b.w - 400) / max(1, n - 1)), 2500))
        mid = x0 + b.w / 2
        trunk = {net: snap(mid + (i - (n - 1) / 2) * space) for i, net in enumerate(b.nets)}
        taps = b.draw(lay, x0, y0, trunk)
        for net, ys in taps.items():
            tx = trunk[net]
            if net in bus:
                lay.square("v3", tx, bus[net], 260)
                lay.square("m4", tx, bus[net], 380)
                ends[net].append(tx)
                ys = ys + [bus[net]]
            if net in edge and (net, k) in (("inp", "pair"), ("inn", "pair"), ("cmfb_ctl", "top"),
                                            ("outp", "pcas"), ("outn", "pcas"), ("ibias", "top")):
                ys = ys + [edge[net]]
                lay.label(net, "m3", tx, edge[net])
            lay.vwire("m3", tx, min(ys), max(ys))
    for region, net in (("n", "vss"), ("tail", "tail"), ("p", "vdd")):
        for rx in rings[region][1]:
            lay.stack("m1", "m4", rx, bus[net])
            ends[net].append(rx)
    for net, xs in ends.items():
        lay.hwire("m4", min(xs), max(xs), bus[net])
    lay.label("vss", "m4", min(ends["vss"]), bus["vss"])
    lay.label("vdd", "m4", max(ends["vdd"]), bus["vdd"])
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, f"{ota.NAME}_{round(scale * 100)}.gds")
    lay.write(path)
    return path, ota.NAME


def area_um2(gds, cell):
    (x0, y0), (x1, y1) = next(c for c in gdstk.read_gds(gds).cells if c.name == cell).bounding_box()
    return (x1 - x0) * (y1 - y0)


def pex_netlist(gds, cell, ports=ota.PORTS):
    """RC-extracted `.subckt` with the schematic's port order."""
    r = subprocess.run([os.path.join(REPO, "scripts", "pex_block.sh"), gds, cell],
                       capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(r.stdout + r.stderr)
    with open(r.stdout.strip()) as f:
        text = re.sub(r"\n\+", " ", f.read())
    head = re.search(rf"^\.subckt {cell} (.*)$", text, re.M)
    if sorted(head[1].split()) != sorted(ports):
        raise RuntimeError(f"extracted ports {head[1]} are not {ports}")
    return text.replace(head[0], f".subckt {cell} " + " ".join(ports))


if __name__ == "__main__":
    for s in (1.0, 0.25):
        g = generate(s)
        print(g, f"{area_um2(*g):.0f} um2")
