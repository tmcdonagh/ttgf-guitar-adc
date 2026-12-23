# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""Layout of sc_cmfb (Plan 2 Task 11), for OTA1 (scale 1) and OTA2 (scale 0.25).

    gds, cell = generate(1.0)          # cell "sc_cmfb", ports labelled
    ref = netlist(1.0)                 # LVS reference: the caps as MOM unit cells

Switches: one row for the a side and one for the b side of the caps, per polarity. Read left
to right a row is outp - ap - vcm - an - outn (ctl - bp - vbias_ref - bn - ctl), so the p and
n halves mirror each other and every gate column serves both rows. Caps: one row of six equal
units, Cc = 2, Cs = 1 per side; p and n each get one edge place. Their a plates leave on tracks
below the row and their b plates above it, on Metal4 over to the switches' Metal3 trunks.
Sizes come from analog/blocks/cmfb.py; wiring rules from lay.py.
"""
import os
import re
import sys

import gdstk

HERE = os.path.dirname(os.path.abspath(__file__))
ANALOG = os.path.dirname(HERE)
sys.path[:0] = [p for p in (HERE, ANALOG, os.path.join(ANALOG, "blocks")) if p not in sys.path]
import cmfb  # noqa: E402
import momcap  # noqa: E402
import specs  # noqa: E402
from lay import IMP_TAP, PITCH, RING, RING_GAP, SP, WIRE, Block, Layout, snap  # noqa: E402

NF = 10                                           # fingers per unit: tall, narrow units
UNITS = ("CCp", "CCn", "CSp", "CSn", "CCp", "CCn")
EDGE = RING + RING_GAP + IMP_TAP
ROWS = (("XS1a", "XS2a", "XS2c", "XS1c"), ("XS1b", "XS2b", "XS2d", "XS1d"))


def _caps(scale):
    s = specs.load()
    return s["cmfb.cc_ff"] * scale, s["cmfb.cs_ff"] * scale


def _parse(scale):
    """Schematic devices (d, g, s, w, l in nm) and caps (a, b)."""
    dev, cap = {}, {}
    for ln in cmfb.netlist(*_caps(scale)).splitlines():
        t = ln.split()
        if ln.startswith("X"):
            f = dict(x.split("=") for x in t if "=" in x)
            dev[t[0]] = (t[1], t[2], t[3], *(snap(float(f[k][:-1]) * 1e3) for k in "wl"))
        elif ln.startswith("C"):
            cap[t[0]] = (t[1], t[2])
    return dev, cap


def _unit_name(scale):
    return f"momcap_u{round(_caps(scale)[1] * 1000)}_{NF}"


def netlist(scale=1.0):
    cc, cs = _caps(scale)
    assert cc == 2 * cs
    u, out = _unit_name(scale), []
    for ln in cmfb.netlist(cc, cs).splitlines():
        if m := re.match(r"(C\w+) (\S+) (\S+) ", ln):
            out += [f"X{m[1]}{i} {m[2]} {m[3]} {u}" for i in range(UNITS.count(m[1]))]
        else:
            out.append(ln)
    return "\n".join([f".subckt {u} a b", ".ends", *out, ""])


def generate(scale=1.0):
    """Write the GDS; returns (path, "sc_cmfb")."""
    lay = Layout(cmfb.NAME)
    dev, cap = _parse(scale)
    blocks = {}
    for pol, ph in (("n", ""), ("p", "b")):
        rows = [[d + pol for d in r] for r in ROWS]
        blocks[pol] = Block(rows, dev, bars={f"phi1{ph}": "b", f"phi2{ph}": "t"}, dummies=False)
    stacked = scale == 1.0                        # its caps are tall enough for N under P
    # --- caps: x to the right of the switches, y = 0 at the bottom of the units
    ff = _caps(scale)[1]
    uw, uh = momcap._size(ff, NF, NF - 1)
    unit = momcap._unit(lay.lib, ff, NF, False, NF - 1)
    plates = {p: sorted({cap[u][i] for u in UNITS}) for i, p in enumerate("ab")}
    ty = {("a", n): -SP - WIRE // 2 - i * PITCH for i, n in enumerate(plates["a"])}
    ty |= {("b", n): uh + SP + WIRE // 2 + i * PITCH for i, n in enumerate(plates["b"])}
    bus = {n: y for (_, n), y in ty.items()}
    # --- switches, centred on the caps' height; nets shared by N and P line up or get a bus
    nets = {k: b.nets for k, b in blocks.items()}
    allnets = sorted(set(nets["n"]) | set(nets["p"]))
    order = {k: allnets if stacked else nets[k] for k in blocks}
    mid = (min(bus.values()) + max(bus.values())) // 2
    for i, n in enumerate(("vcm", "vbias_ref")):
        bus[n] = snap(mid - PITCH / 2 + i * PITCH)
    hb = blocks["n"].hi - blocks["n"].lo
    slot = {k: len(order[k]) * PITCH for k in blocks}
    total = (2 * (hb + 2 * EDGE) + 400) if stacked else hb
    ends = {n: [] for n in bus}
    trunks, x = {}, EDGE
    lo_y, hi_y = [], []
    for i, (k, b) in enumerate(blocks.items()):
        assert b.hi - b.lo == hb
        yb = snap(mid - total / 2 + ((EDGE + i * (hb + 2 * EDGE + 400)) if stacked else 0))
        trunk = {n: snap(x + (j + 0.5) * PITCH) for j, n in enumerate(order[k])}
        taps = b.draw(lay, snap(x + (slot[k] - b.w) / 2), yb - b.lo, trunk)
        e, _ = lay.ring(k, (x, yb, snap(x + slot[k]), yb + hb), None)
        lay.label("vss" if k == "n" else "vdd", "m1", x, e[1] + IMP_TAP + RING // 2)
        lo_y.append(e[1])
        hi_y.append(e[3])
        for n, ys in taps.items():
            trunks.setdefault((trunk[n], n), []).extend(ys)
        if not stacked or i:
            x = snap(x + slot[k] + 2 * EDGE + 400)
    x_cap = x - EDGE - 400 + SP + WIRE + SP
    bottom = min(lo_y + [min(bus.values()) - WIRE // 2])
    for (tx, n), ys in trunks.items():
        if n in bus:
            lay.square("v3", tx, bus[n], 260)
            lay.square("m4", tx, bus[n], WIRE)
            ends[n].append(tx)
            ys = ys + [bus[n]]
        if n in cmfb.PORTS and tx == min(t for t, m in trunks if m == n):
            ys = ys + [bottom]
            lay.label(n, "m3", tx, bottom)
        lay.vwire("m3", tx, min(ys), max(ys))
    # --- caps and their tracks
    xs = {key: [] for key in ty}
    for i, u in enumerate(UNITS):
        ux = x_cap + i * (uw + momcap.GAP_X)
        lay.cell.add(gdstk.Reference(unit, (ux / 1e3, 0)))
        for p, n, yu in (("a", cap[u][0], WIRE // 2), ("b", cap[u][1], uh - WIRE // 2)):
            cx = snap(ux + uw / 2)
            lay.vwire("m2", cx, yu, ty[p, n])
            lay.square("v2", cx, ty[p, n], 260)
            xs[p, n].append(cx)
    for (p, n), cx in xs.items():
        left = x_cap - SP - WIRE // 2
        lay.hwire("m3", left, max(cx), ty[p, n])
        lay.square("v3", left, ty[p, n], 260)
        ends[n].append(left)
    for n, ex in ends.items():
        lay.hwire("m4", min(ex), max(ex), bus[n])
    path = os.path.join(momcap.OUT, f"{cmfb.NAME}_{round(scale * 100)}.gds")
    os.makedirs(momcap.OUT, exist_ok=True)
    lay.write(path)
    return path, cmfb.NAME


if __name__ == "__main__":
    for s in (1.0, 0.25):
        print(generate(s))
