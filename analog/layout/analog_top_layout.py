# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""The drawn analog macro (Plan 3 Task 4): floorplan.py's blocks, supplies and signal wiring.

    gds, cell = generate()            # build/layout/adc_analog.gds

Supplies are a comb on Metal4: a VGND stripe on the left edge, a VDPWR stripe on the right, and
between the rows of blocks one rail from each, with a tab down or up to every block's own Metal4
supply bus. Signals are routed by router.py around them."""
import functools
import os
import re
import subprocess
import sys

import gdstk

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "blocks")]
import analog_top  # noqa: E402
import clockgen  # noqa: E402
import floorplan as F  # noqa: E402
import momcap  # noqa: E402
import router as R  # noqa: E402

VDD, VSS = analog_top.VDD, analog_top.VSS
X0, X1 = 2.0, 250.0                    # um: outer edges of the two stripes
STRIPE = 5.0

# Where each port leaves the macro: (metal, x, y) of a 0.38 um square, um. ua2 / ua3 are above
# their pads; the rest leaves towards the digital macro.
PORTS = {"ua0": (2, 251.5, 3.3), "ua1": (2, 251.5, 6.6), "ua2": (4, 239.98, 0.5),
         "ua3": (4, 196.3, 0.5), "sel_ext": (2, 251.5, 314.0), "probe_en": (2, 251.5, 316.0),
         "mod_clk": (2, 251.5, 281.6), "adc_bit": (2, 251.5, 260.0), "adc_fb": (2, 251.5, 209.0)}

QUIET = ("s1", "s2", "b1", "b2", "a1", "a2", "d1", "d2", "o1", "o2", "ctl", "vref", "vcm", "ibn",
         "ua0", "ua2", "buf", "vinp")
NOISY = ("p1", "p2", "cmp_clk", "mod_clk", "adc_", "sel", "ch")


def kind(net):
    if net == "sel_ext":
        return "plain"                 # a static pin
    return "noisy" if net.startswith(NOISY) else "quiet" if net.startswith(QUIET) else "plain"


# Metal4 rails (um): net, y from, y to, x where it ends. VGND starts at the left stripe, VDPWR at
# the right one. Tabs (net, x0, y0, x1, y1) join them to blocks.
RAILS = ((VDD, 2.5, 6.6, 174.6), (VSS, 7.4, 11.6, 230.0), (VDD, 43.4, 46.6, 18.5), (VSS, 48.6, 52.0, 126.0),
         (VDD, 55.2, 59.0, 126.2), (VSS, 59.8, 61.8, 206.0), (VDD, 141.2, 144.2, 146.5),
         (VSS, 174.0, 177.4, 221.0), (VDD, 207.0, 210.6, 9.8), (VSS, 240.4, 244.0, 222.0),
         (VDD, 277.0, 281.0, 99.0), (VDD, 305.0, 308.6, 126.2), (VSS, 309.6, 312.8, 242.0))


def _bus(inst, pin):
    """The supply pin's box in um and its metal."""
    (m, pts), = F.pins(inst)[pin]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return m, (min(xs) / 1e3, min(ys) / 1e3, max(xs) / 1e3, max(ys) / 1e3)


def _nm(*box):
    return tuple(round(v * 200) * 5 for v in box)


def _vias(n, box):
    """Vias n filling a box (nm), 0.06 um inside it."""
    def line(a, b):
        k = (b - a - 2 * 60 - R.VIA) // 660 + 1
        s = (a + b - R.VIA - (k - 1) * 660) // 10 * 5
        return [s + 660 * i for i in range(k)]
    return [(f"v{n}", (x, y, x + R.VIA, y + R.VIA)) for x in line(box[0], box[2])
            for y in line(box[1], box[3])]


@functools.cache
def supplies():
    """{VDPWR / VGND: [(metal or via, box in nm)]}: stripes, rails, tabs and the straps that
    join Metal3 supply trunks."""
    out = {VSS: [(4, _nm(X0, 5, X0 + STRIPE, 320.36))],
           VDD: [(4, _nm(X1 - STRIPE, 5, X1, 320.36))]}
    for net, y0, y1, end in RAILS:
        out[net].append((4, _nm(X0, y0, end, y1) if net == VSS else _nm(end, y0, X1, y1)))

    def rail(net, y):
        """The rail of this net nearest to y."""
        return min(((y0, y1, e) for n, y0, y1, e in RAILS if n == net),
                   key=lambda r: min(abs(r[0] - y), abs(r[1] - y)))

    for inst, (name, _) in analog_top.instances().items():
        for pin, net in (("vdd", VDD), ("vss", VSS)):
            if pin not in F.pins(inst) or len(F.pins(inst)[pin]) != 1:
                continue
            m, (x0, y0, x1, y1) = _bus(inst, pin)
            if inst == "XQ":           # other buses lie outside its own: leave sideways
                r = rail(VSS, y0)
                out[net] += [(4, _nm(x1 - 1, y0, X1, y1)), (4, _nm(x1 + 1, y0, X1, y0 + 3.0))] \
                    if net == VDD else [(4, _nm(x0 - 3, r[0], x0 - 0.5, y1)),
                                        (4, _nm(x0 - 3, y0, x0 + 1, y1))]
            elif m == 4:                                   # fill from the bus to the rail
                r = rail(net, (y0 + y1) / 2)
                out[net].append((4, _nm(x0, min(y0, r[0]), x1, max(y1, r[1]))))
            elif m == 3:
                # decap / reference trunk: to the rail it crosses, or up / down to the next one
                r = next((q for n, *q in RAILS if n == net and q[0] < y1 - 1 and q[1] > y0 + 1),
                         None) or rail(net, (y0 + y1) / 2)
                wide = _nm(x0, min(y0, r[0]), x1, max(y1, r[1]))
                out[net] += [(3, wide), *_vias(3, (wide[0], *_nm(r[0]), wide[2], *_nm(r[1])))]
                end = max(r[2], x1 + 0.5) if net == VSS else min(r[2], x0 - 0.5)
                out[net].append((4, _nm(X0, r[0], end, r[1]) if net == VSS
                                 else _nm(end, r[0], X1, r[1])))
    # clkgen: its Metal3 tie straps, extended to the rails below (VDPWR) and above (VGND)
    for pin, m, pts in F.metal("XG"):
        xs, ys = [p[0] / 1e3 for p in pts], [p[1] / 1e3 for p in pts]
        if m == 3 and pin in ("vdd", "vss") and max(ys) - min(ys) > 15:
            net, r = (VDD, (277.0, 281.0)) if pin == "vdd" else (VSS, (309.6, 312.8))
            w = _nm(min(xs), min(*ys, r[0]), max(xs), max(*ys, r[1]))
            out[net] += [(3, w), *_vias(3, (w[0], *_nm(r[0]), w[2], *_nm(r[1])))]
    return out


def _conflicts():
    """Supply metal closer than the minimum to anything else: [(net, metal, box)]."""
    bins = {m: R._Bins() for m in (1, 2, 3, 4)}
    for inst, (_, conn) in analog_top.instances().items():
        for pin, m, pts in F.metal(inst):
            for b in R.rects(pts):
                bins[m].add(b, conn.get(pin, inst))
    for net in (VDD, VSS):
        for m, b in supplies()[net]:
            if not isinstance(m, str):
                bins[m].add(b, net)
    return [(net, m, b) for net in (VDD, VSS) for m, b in supplies()[net]
            if not isinstance(m, str) and bins[m].hits(b, net, R.SPACE)]


def nets():
    """Router input: {net: Net}. Supplies count as one pin plus every block pin without Metal4."""
    out, metal = {}, {}
    for inst, (cell, conn) in analog_top.instances().items():
        for pin, m, pts in F.metal(inst):
            if pin:
                metal.setdefault(conn[pin], []).append((m, pts))
        for pin, shapes in F.pins(inst).items():
            net = conn[pin]
            if cell.startswith("momcap"):      # reach an array anywhere on its wiring
                shapes = [(m, pts) for p, m, pts in F.metal(inst) if p == pin]
            if cell == clockgen.ANTENNA and pin in "ab":
                # on Metal3, so the diode is there before Metal4 is etched
                shapes = [(m, pts) for p, m, pts in F.metal(inst) if p == pin and m == 3]
            if net in (VDD, VSS) and pin in ("vdd", "vss"):
                if shapes[0][0] in (3, 4) or cell == "clkgen":
                    continue                       # supplies() joins these
                # tap rings and cell rails: one connection on each side
                boxes = [(m, R._poly(b)) for p, m, pts in F.metal(inst) if p == pin and m != 2
                         for b in R.rects(pts)]
                mid = (min(b[0][0] for _, b in boxes) + max(b[2][0] for _, b in boxes)) / 2
                for side in (-1, 1):
                    out.setdefault(net, []).append(
                        [b for b in boxes if ((b[1][0][0] + b[1][2][0]) / 2 - mid) * side >= 0])
            else:
                out.setdefault(net, []).append(shapes)
    for port, (m, x, y) in PORTS.items():
        x, y = round(x * 200) * 5, round(y * 200) * 5
        out[port].append([(m, R._poly((x - R.H, y - R.H, x + R.H, y + R.H)))])
    for net in (VDD, VSS):
        out[net].insert(0, [(m, R._poly(b)) for m, b in supplies()[net] if not isinstance(m, str)])
    return {k: R.Net(v, "plain" if k in (VDD, VSS) else kind(k), metal[k])
            for k, v in out.items() if len(v) > 1}


def regions():
    """Clocks and data stay off the quiet blocks; nothing needs to cross the MOM arrays."""
    out = []
    for inst in ("XA1p", "XA1n", "XO1", "XIN", "XREF", "XA2p", "XA2n", "XO2", "XB"):
        x0, y0, x1, y1 = (round(v * 1e3) for v in F.box(inst))
        out.append((x0, y0, x1, y1, 0.0, 4.0))
    return out


@functools.cache
def wiring():
    routed = nets()
    shapes = [(m, pts) for inst, (_, conn) in analog_top.instances().items()
              for pin, m, pts in F.metal(inst) if conn.get(pin) not in routed]
    vias = [v for i in F.PLACE for v in F.vias(i)]
    vias += [s for v in supplies().values() for s in v if isinstance(s[0], str)]
    area = (0, 0, round(F.SIZE[0] * 1e3), round(F.SIZE[1] * 1e3))
    return R.route(area, shapes, routed, vias, regions=regions(), log=print)


LAYER = {1: 34, 2: 36, 3: 42, 4: 46, "v1": 35, "v2": 38, "v3": 40}


def _draw(top, shapes):
    for m, b in shapes:
        top.add(gdstk.rectangle((b[0] / 1e3, b[1] / 1e3), (b[2] / 1e3, b[3] / 1e3),
                                layer=LAYER[m]))


def generate(probe=False):
    """Write the GDS; returns (path, cell). probe=True: a copy for extraction in which every
    net between blocks carries its name, so it comes out as a port."""
    top = gdstk.Cell(analog_top.NAME)
    top.add(*(F.reference(i) for i in F.PLACE))
    for net, shapes in (*supplies().items(), *wiring().items()):
        _draw(top, shapes)
        _notches(top, shapes, [(m, pts) for i, (_, conn) in analog_top.instances().items()
                               for pin, m, pts in F.metal(i) if conn.get(pin) == net])
    for port, (m, x, y) in PORTS.items():
        top.add(gdstk.Label(port, (x, y), layer=LAYER[m], texttype=10))
    for net, x in ((VSS, X0 + STRIPE / 2), (VDD, X1 - STRIPE / 2)):
        top.add(gdstk.Label(net, (x, 160), layer=LAYER[4], texttype=10))
    if probe:
        for net, shapes in wiring().items():
            if net not in PORTS and net not in (VDD, VSS):
                m, b = next(s for s in shapes if not isinstance(s[0], str))
                top.add(gdstk.Label(net, ((b[0] + b[2]) / 2e3, (b[1] + b[3]) / 2e3),
                                    layer=LAYER[m], texttype=10))
    path = os.path.join(momcap.OUT, f"{analog_top.NAME}{'_probe' if probe else ''}.gds")
    F.library(top).write_gds(path)
    return path, analog_top.NAME


def net_caps():
    """{frozenset((net, net)): fF} between the nets that join blocks; what couples to a node
    inside a block counts as capacitance to VGND."""
    names = {n for _, c in analog_top.instances().values() for n in c.values()} - {"qb"}
    out = {}
    for pair, v in momcap.extract(*generate(probe=True)).items():
        known = [n for n in pair if n in names]
        if not known or (len(known) == 1 and known[0] in (VDD, VSS)):
            continue
        key = frozenset(known if len(known) == 2 else (known[0], VSS))
        if len(key) == 2:
            out[key] = out.get(key, 0) + v
    return out


def pex_netlist(resistance=False):
    """`.subckt adc_analog <analog_top.PORTS>` of the drawn macro: transistors, resistors and
    every wiring capacitance, MOM arrays included, and on request every wire's resistance (6,000
    resistors, two thirds of them in the supplies). Every net between blocks keeps its name inside,
    as in analog_top.netlist("sim")."""
    gds, cell = generate(probe=True)
    r = subprocess.run([os.path.join(os.path.dirname(os.path.dirname(HERE)), "scripts",
                                     "pex_block.sh"), gds, cell],
                       capture_output=True, text=True, env={**os.environ, "PEX_R": str(int(resistance))})
    if r.returncode:
        raise RuntimeError(r.stdout + r.stderr)
    with open(r.stdout.strip()) as f:
        text = re.sub(r"\n\+", " ", f.read())
    ports = re.search(rf"^\.subckt {cell} (.*)$", text, re.M)[1].split()
    want = {n for _, c in analog_top.instances().values() for n in c.values()} - {"qb"}
    if set(ports) != want:
        raise RuntimeError(f"extracted nets differ: {sorted(set(ports) ^ want)}")
    dc = [f"Rdc{k}{x} s{k}{x} o{k}{x} {analog_top.modulator.R_DC:g}" for k in (1, 2) for x in "pn"]
    return (re.sub(rf"^(\.subckt|\.ends) {cell}\b", rf"\1 {cell}_pex", text, flags=re.M)
            + "\n".join([f".subckt {cell} " + " ".join(analog_top.PORTS),
                         "Xpex " + " ".join(ports) + f" {cell}_pex", *dc, f".ends {cell}", ""]))


def _notches(top, shapes, metal):
    """Fill gaps narrower than the minimum spacing between two parts of one net: the new shapes
    and the metal it already has."""
    own = {m: [gdstk.rectangle((b[0] / 1e3, b[1] / 1e3), (b[2] / 1e3, b[3] / 1e3))
               for k, b in shapes if k == m] for m in (1, 2, 3, 4)}
    reach = {m: [p.bounding_box() for p in v] for m, v in own.items()}
    for m, pts in metal:
        q = gdstk.Polygon([(x / 1e3, y / 1e3) for x, y in pts])
        (a, b), (c, d) = q.bounding_box()
        if any(a < r[1][0] + 1 and r[0][0] < c + 1 and b < r[1][1] + 1 and r[0][1] < d + 1
               for r in reach[m]):
            own[m].append(q)
    g = R.SPACE / 2e3 - 0.001
    for m, polys in own.items():
        if not polys:
            continue
        grown = gdstk.offset(polys, g, join="miter", use_union=True, precision=1e-4)
        closed = gdstk.offset(grown, -g, join="miter", use_union=True, precision=1e-4)
        for p in gdstk.boolean(closed, polys, "not", precision=1e-4):
            (a, b), (c, d) = p.bounding_box()
            if min(c - a, d - b) > 0.004:
                if max(c - a, d - b) < R.WIRE / 1e3:       # the neck between two corners
                    h = R.WIRE / 2e3
                    x, y = (a + c) / 2, (b + d) / 2
                    a, b, c, d = x - h, y - h, x + h, y + h
                box = [round(v * 200) / 200 for v in (a, b, c, d)]
                if box[2] > box[0] and box[3] > box[1]:
                    top.add(gdstk.rectangle(box[:2], box[2:], layer=LAYER[m]))


if __name__ == "__main__":
    for c in _conflicts():
        print("supply conflict", c)
    print(*generate())
