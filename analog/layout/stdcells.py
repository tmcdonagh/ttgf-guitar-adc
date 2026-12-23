# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""Row placement and routing of a few gf180mcu_fd_sc_mcu7t5v0 cells (Plan 2 Task 12).

    route(lay, rows, ports)

rows: bottom to top, lists of instance lines as clockgen.cell() writes them, or TIE for a pair
of well / substrate tie cells that carries the supply straps. Rows abut and share rails, so
every second row is flipped. Wiring follows lay.py's layer directions: from each pin a via
stack and a vertical Metal3 drop to the net's horizontal Metal4 lane. Nets are placed one
after the other, shortest first, each on the free lane with the least Metal3; a net that finds
no lane is moved to the front and everything is placed again (fixed seed: same result)."""
import functools
import random
import re

import gdstk

from clockgen import PREFIX, STD_CELL_LEF, STD_CELL_SPICE
from lay import PITCH, VIA, WIRE, snap

GDS = STD_CELL_LEF.replace("/lef/", "/gds/").replace(".lef", ".gds")
ROW = 3920
TIE = "tie"
TIE_W = 1120
TIE_MAX = 28000                        # DF.13 / DF.14 (5 V cells): COMP within 15 um of a tap


@functools.cache
def _library():
    return {c.name: c for c in gdstk.read_gds(GDS).cells}


@functools.cache
def _lef():
    return open(STD_CELL_LEF).read()


@functools.cache
def _macro(name):
    """(width nm, {pin: [centres (x, y) nm where a via pad lies inside the pin]})."""
    m = re.search(rf"MACRO {name}\n(.*?)END {name}\n", _lef(), re.S)[1]
    width = snap(float(re.search(r"SIZE ([\d.]+) BY", m)[1]) * 1e3)
    pins = {}
    for p in re.finditer(r"PIN (\S+)\n(.*?)END \1\n", m, re.S):
        if p[1].startswith("V"):
            continue
        shapes = []
        for kind, pts in re.findall(r"\b(RECT|POLYGON)\s+([\d.\s-]+);", p[2]):
            v = [float(x) for x in pts.split()]
            shapes.append(gdstk.rectangle(v[:2], v[2:]) if kind == "RECT"
                          else gdstk.Polygon(list(zip(v[::2], v[1::2]))))
        # a full via pad where it fits, else the via with 60 nm of the pin's own metal on two
        # opposite sides (V1.3)
        room = (gdstk.offset(shapes, -(WIRE / 2e3 - 1e-4), use_union=True)
                or gdstk.offset(shapes, -(VIA / 2e3 + 0.02 - 1e-4), use_union=True))
        pts = []
        for poly in room:
            (x0, y0), (x1, y1) = poly.bounding_box()
            dx, dy = (5 if b - a < 0.1 else 20 for a, b in ((x0, x1), (y0, y1)))
            grid = [(x / 1e3, y / 1e3) for x in range(snap(x0 * 1e3), snap(x1 * 1e3) + 1, dx)
                    for y in range(snap(y0 * 1e3), snap(y1 * 1e3) + 1, dy)]
            pts += [(round(x * 1e3), round(y * 1e3))
                    for (x, y), ok in zip(grid, poly.contain(*grid)) if ok] if grid else []
        if not pts:
            raise ValueError(f"{name}.{p[1]}: no room for a via")
        if not gdstk.offset(shapes, -(WIRE / 2e3 - 1e-4), use_union=True):
            pts = [q for q in pts if any(not gdstk.boolean(gdstk.rectangle(
                ((q[0] - VIA / 2 - ex) / 1e3, (q[1] - VIA / 2 - ey) / 1e3),
                ((q[0] + VIA / 2 + ex) / 1e3, (q[1] + VIA / 2 + ey) / 1e3)), shapes, "not",
                precision=1e-4) for ex, ey in ((60, 0), (0, 60)))]
            if not pts:
                raise ValueError(f"{name}.{p[1]}: no room for a via")
        # a few per pin are enough: the lowest and highest place of every 80 nm in x
        col = {}
        for q in sorted(pts):
            col.setdefault(q[0] // 80, {}).setdefault(q[0], []).append(q[1])
        pins[p[1]] = sorted({(x, y) for c in col.values() for x, ys in [min(c.items())]
                             for y in (min(ys), max(ys))})
    return width, pins


@functools.cache
def subckt(name):
    """The PDK's `.subckt` text of one cell."""
    return re.search(rf"^\.subckt {name} .*?^\.ends.*?$", open(STD_CELL_SPICE).read(),
                     re.S | re.M | re.I)[0]


def tied(row):
    """The row with tie cells at both ends and wherever the last ones would be too far away."""
    out, x = [TIE], 0
    for ln in row:
        w = _macro(ln.split()[-1])[0]
        if x + w > TIE_MAX:
            out.append(TIE)
            x = 0
        out.append(ln)
        x += w
    return out + [TIE]


def _clash(a, b):
    """Two wires on one layer, (position, from, to, net), closer than a pitch."""
    return (a[3] != b[3] and abs(a[0] - b[0]) < PITCH
            and a[1] < b[2] + PITCH and b[1] < a[2] + PITCH)


def _assign(order, pins, lanes, fixed):
    """Place the nets in this order; returns ({net: (lane y, x from, x to, drops)}, None) or
    (None, the net that found no lane)."""
    m3, m4, out = list(fixed), [], {}
    for net in order:
        best = None
        for y in lanes:
            cost, drops = 0, []
            for cand in pins[net]:
                ok = [(abs(py - y), px, py) for px, py in cand
                      if not any(_clash((px, min(py, y), max(py, y), net), w) for w in m3)
                      and not any(0 < abs(px - q[0]) < PITCH for q in drops)]
                if not ok:
                    break
                d, px, py = min(ok)
                cost += d
                drops.append((px, py))
            else:
                xs = [d[0] for d in drops]
                if (best is None or cost < best[0]) and not any(
                        _clash((y, min(xs), max(xs), net), w) for w in m4):
                    best = (cost, y, min(xs), max(xs), drops)
        if best is None:
            return None, net
        _, y, x0, x1, drops = best
        out[net] = (y, x0, x1, drops)
        m4.append((y, x0, x1, net))
        m3 += [(px, min(py, y), max(py, y), net) for px, py in drops]
    return out, None


def route(lay, rows, ports, margin=0):
    """Draw everything. margin: how far lanes may lie outside the rows. Returns the box."""
    used, pins, m3 = set(), {}, []
    height, right = len(rows) * ROW, 0

    def put(name, x, r):
        used.add(name)
        flip = r % 2 == 1
        lay.cell.add(gdstk.Reference(_library()[name], (x / 1e3, (r + flip) * ROW / 1e3),
                                     x_reflection=flip))
        return (lambda p: (x + p[0], (r + 1) * ROW - p[1])) if flip else \
            (lambda p: (x + p[0], r * ROW + p[1]))

    for r, row in enumerate(rows):
        x = 0
        for item in row:
            if item == TIE:
                for net in ("vdd", "vss"):
                    put(PREFIX + "filltie", x, r)
                    c = x + TIE_W // 2
                    x += TIE_W
                    if r:
                        continue                       # the bottom row's straps reach every rail
                    m3.append((c, 0, height, net))
                continue
            t = item.split()
            width, shapes = _macro(t[-1])
            at = put(t[-1], x, r)
            order = subckt(t[-1]).splitlines()[0].split()[2:]
            for pin, net in zip(order, t[1:-1]):
                if pin in shapes:
                    pins.setdefault(net, []).append([at(p) for p in shapes[pin]])
            x += width
        right = max(right, x)
    # a strap must leave every pin a place for its own drop
    m3 = [w for w in m3 if all(any(abs(q[0] - w[0]) >= PITCH for q in cand)
                               for cs in pins.values() for cand in cs)]
    assert min(sum(w[3] == n for w in m3) for n in ("vdd", "vss")) >= (2 if len(rows) > 2 else 1)
    for c, a, b, net in m3:
        lay.vwire("m3", c, a, b)
        for k in range(net == "vdd", len(rows) + 1, 2):
            lay.stack("m1", "m3", c, k * ROW)
    for k in range(len(rows) + 1):                     # rails across rows of unequal length
        lay.rect("m1", 0, k * ROW - 300, right, k * ROW + 300)
        lay.label(("vss", "vdd")[k % 2], "m1", 300, k * ROW)
    for c in {u for u in used if isinstance(u, str)}:
        for d in [_library()[c], *_library()[c].dependencies(True)]:
            if d not in lay.lib.cells:
                lay.lib.add(d)

    lanes = range(snap(WIRE - margin), height + margin, PITCH)

    def span(net):
        xs = [sum(p[0] for p in c) / len(c) for c in pins[net]]
        return max(xs) - min(xs)

    order = sorted(pins, key=lambda n: (span(n), n))
    rng = random.Random(1)
    for i in range(4000):
        if i % 25 == 24:                               # going round in circles
            rng.shuffle(order)
        wires, stuck = _assign(order, pins, lanes, m3)
        if not stuck:
            break
        order.remove(stuck)
        order.insert(0, stuck)
    else:
        raise RuntimeError(f"unroutable, last stuck net {stuck}")
    for net, (y, x0, x1, drops) in wires.items():
        for px, py in drops:
            lay.square("v1", px, py, VIA)              # the pin itself is the Metal1 pad
            lay.stack("m2", "m3", px, py)
            lay.vwire("m3", px, py, y)
            lay.square("v3", px, y, VIA)
        lay.hwire("m4", x0, x1, y)
        if net in ports:
            lay.label(net, "m4", drops[0][0], y)
    return right, height


def reference(netlist):
    """netlist plus the PDK subcircuits it uses."""
    names = sorted({t for t in netlist.split() if t.startswith(PREFIX)})
    return "\n".join(subckt(n) for n in names) + "\n" + netlist
