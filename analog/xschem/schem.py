# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""Writes xschem schematics from a SPICE subcircuit and a placement table.

Devices, sizes and nodes come from the netlist text; the table only says where each device goes.
Pins of one net that are near each other are joined by wires, and every separate piece of a net gets
one name label, so a wrong placement can make a schematic ugly but not wrong. Grid: 10 units."""
import os
import re

GRID = 10
VDD, VSS = "vdd", "vss"
TAP = {(VDD, (0, -1)), (VSS, (0, 1))}       # net, pin direction: drawn as a supply symbol

# symbol: (file, [(pin, x, y)] in netlist order, body box)
MOS_N = [("d", 20, -30), ("g", -20, 0), ("s", 20, 30), ("b", 20, 0)]
MOS_P = [("d", 20, 30), ("g", -20, 0), ("s", 20, -30), ("b", 20, 0)]
MOS_BOX = (-18, -28, 28, 28)
RES = [("m", 0, 30), ("p", 0, -30), ("b", -20, 0)]        # the PDK symbols write M first
TWO = [("p", 0, -30), ("m", 0, 30)]
PDK = {"nfet_03v3": (MOS_N, MOS_BOX), "pfet_03v3": (MOS_P, MOS_BOX), "nfet_06v0_nvt": (MOS_N, MOS_BOX),
       "ppolyf_u_1k": (RES, (-18, -28, 10, 28)), "pplus_u": (RES, (-18, -28, 10, 28))}


def turn(x, y, rot, flip):
    """xschem's instance transform: mirror x first, then rotate clockwise by 90 degrees x rot."""
    x = -x if flip else x
    return [(x, y), (-y, x), (-x, -y), (y, -x)][rot]


class Device:
    """One netlist line: name, nodes, model, parameters."""

    def __init__(self, line, symbols):
        name, *rest = line.split()
        self.par = dict(t.split("=") for t in rest if "=" in t)
        pos = [t for t in rest if "=" not in t]
        self.name, self.nodes, self.model = name, pos[:-1], pos[-1]
        kind = name[0].upper()
        if kind in "CR":
            self.sym, self.pins, self.box = {"C": "capa.sym", "R": "res.sym"}[kind], TWO, (-12, -28, 12, 28)
            self.attr = dict(name=name, m=1, value=self.model)
        elif self.model in PDK:
            self.sym = f"symbols/{self.model}.sym"
            self.pins, self.box = PDK[self.model]
            p = self.par
            self.attr = dict(name=name[1:], spiceprefix="X", model=self.model, m=p.get("m", 1))
            if "r_length" in p:
                self.attr.update(L=p["r_length"], W=p["r_width"])
            else:
                self.attr.update(L=p["l"], W=p["w"], nf=1, nrd=0, nrs=0, sa=0, sb=0, sd=0)
                self.attr.update({k: p.get(k, 0) for k in ("ad", "as", "pd", "ps")})
        else:
            s = symbols[self.model]
            self.sym, self.pins, self.box = f"{self.model}.sym", s.pins, s.box
            self.nodes = s.drawn_nodes(self.nodes)
            self.attr = dict(name=name)
        assert len(self.pins) == len(self.nodes), line


def parse(spice):
    """(cell, ports, device lines) of the one subcircuit in `spice`"""
    lines = re.sub(r"\n\+", " ", spice).splitlines()
    head = [i for i, s in enumerate(lines) if s.startswith(".subckt ")]
    assert len(head) == 1, "expected one .subckt"
    _, cell, *ports = lines[head[0]].split()
    body = lines[head[0] + 1:next(i for i, s in enumerate(lines) if s.startswith(".ends"))]
    return cell, ports, [s for s in body if s.strip() and not s.startswith("*")]


class Symbol:
    """Block symbol: a box, or lines given as `art`. `pins` is in netlist order. Supplies named in
    `hidden` (first=True when they come before the pins) are written by the format, not drawn."""

    def __init__(self, name, pins, box, art=None, hidden=(), first=False, kind="subcircuit", text=None,
                 outputs=(), labels=None):
        self.name, self.pins, self.box, self.art = name, pins, box, art
        self.hidden, self.first, self.kind, self.text = list(hidden), first, kind, text
        self.outputs, self.labels = outputs, labels or {}

    def drawn_nodes(self, nodes):
        if not self.hidden:
            return nodes
        n = len(self.hidden)
        hid, seen = (nodes[:n], nodes[n:]) if self.first else (nodes[-n:], nodes[:-n])
        assert hid == self.hidden, f"{self.name}: supplies {hid}"
        return seen

    def write(self, folder):
        extra = " ".join(self.hidden)
        if self.kind == "subcircuit":       # xschem adds the `extra` attributes to the .subckt ports
            extra = " ".join("@" + h for h in self.hidden)
        order = ["@pinlist"] if not extra else [extra, "@pinlist"] if self.first else ["@pinlist", extra]
        out = ["v {xschem version=3.4.5 file_version=1.2}", "G {}",
               f'K {{type={self.kind}\nformat="@name {" ".join(order)} @symname"\ntemplate="name=x1'
               + ("".join(f" {h}={h}" for h in self.hidden) + '"' + f'\nextra="{" ".join(self.hidden)}"'
                  if extra and self.kind == "subcircuit" else '"') + "}",
               "V {}", "S {}", "E {}"]
        x0, y0, x1, y1 = self.box
        art = self.art
        if art is None:
            art = [[(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]]
            for _, x, y in self.pins:
                q = (max(x0, min(x, x1)), max(y0, min(y, y1)))
                art.append([(x, y), q])
        for path in art:
            for (a, b), (c, d) in zip(path, path[1:]):
                if (a, b) > (c, d):
                    a, b, c, d = c, d, a, b
                out.append(f"L 4 {a} {b} {c} {d} {{}}")
        for n, x, y in self.pins:
            io = "inout" if n in (VDD, VSS) else "out" if n in self.outputs else "in"
            out.append(f"B 5 {x - 2.5} {y - 2.5} {x + 2.5} {y + 2.5} {{name={n} dir={io}}}")
            if self.art is None:
                n = self.labels.get(n, n)
                if x <= x0:
                    out.append(f"T {{{n}}} {x0 + 5} {y - 6} 0 0 0.2 0.2 {{}}")
                elif x >= x1:
                    out.append(f"T {{{n}}} {x1 - 5} {y - 6} 0 1 0.2 0.2 {{}}")
                else:
                    out.append(f"T {{{n}}} {x} {y0 + 10 if y <= y0 else y1 - 10} 0 0 0.2 0.2 {{hcenter=true vcenter=true}}")
        tx, ty = self.text or ((x0 + x1) / 2, (y0 + y1) / 2)
        short = self.name.replace("gf180mcu_fd_sc_mcu7t5v0__", "")
        if self.name in ("tg", "tg_s"):       # beside the enable pin; its name says which switch it is
            out.append("T {@name} 8 -28 0 0 0.17 0.17 {}")
            short = ""
        else:
            out.append(f"T {{@name}} {tx} {ty - 8} 0 0 0.2 0.2 {{hcenter=true vcenter=true}}")
        out.append(f"T {{{short}}} {tx} {ty + 6} 0 0 0.17 0.17 {{hcenter=true vcenter=true}}")
        with open(os.path.join(folder, f"{self.name}.sym"), "w") as f:
            f.write("\n".join(out) + "\n")


class Pin:
    def __init__(self, net, x, y, out, owner, name):
        self.net, self.x, self.y, self.out, self.owner, self.name = net, x, y, out, owner, name
        self.at = (x, y)


def norm(a, b):
    return (a, b) if a <= b else (b, a)


def on(p, seg):
    (x0, y0), (x1, y1) = seg
    return min(x0, x1) <= p[0] <= max(x0, x1) and min(y0, y1) <= p[1] <= max(y0, y1)


def crosses(s, t):
    """perpendicular segments that cross (their ends are checked with on())"""
    return s[0][0] <= t[1][0] and t[0][0] <= s[1][0] and min(s[0][1], s[1][1]) <= max(t[0][1], t[1][1]) \
        and min(t[0][1], t[1][1]) <= max(s[0][1], s[1][1])


def overlap(a, b):
    return max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1]))


class Schematic:
    def __init__(self, spice, place, symbols, ports=None, reach=260, notes=(), title="", reaches=None,
                 outputs=()):
        """place: {device: (x, y[, rot[, flip]])}; ports: {port: (x, y)} for ports not in the side
        columns; reach: longest wire between two pins (reaches: per net); notes: [(x, y, text)]"""
        self.cell, self.ports, lines = parse(spice)
        self.outputs = outputs
        self.reach, self.reaches, self.notes, self.title = reach, reaches or {}, list(notes), title
        self.hidden = symbols[self.cell].hidden if self.cell in symbols else []
        self.devs = [Device(s, symbols) for s in lines]
        names = [d.name for d in self.devs]
        assert set(names) == set(place), f"{self.cell}: {set(names) ^ set(place)}"
        self.pins, self.boxes, self.wires, self.labels = [], [], [], []
        for d in self.devs:
            # resistors stand on their head, so that the first node is on top
            x, y, rot, flip = (*place[d.name], *((2, 1) if d.pins is RES else (0, 0)))[:4]
            d.at = x, y, rot, flip
            cx, cy = (d.box[0] + d.box[2]) / 2, (d.box[1] + d.box[3]) / 2
            for net, (n, px, py) in zip(d.nodes, d.pins):
                if n == "b" and d.sym.startswith("symbols/") and "fet" in d.sym:
                    out = (1, 0)
                elif abs(px - cx) / (d.box[2] - d.box[0]) > abs(py - cy) / (d.box[3] - d.box[1]):
                    out = (1 if px > cx else -1, 0)
                else:
                    out = (0, 1 if py > cy else -1)
                qx, qy = turn(px, py, rot, flip)
                self.pins.append(Pin(net, x + qx, y + qy, turn(*out, rot, flip), d, n))
            a, b = turn(*d.box[:2], rot, flip), turn(*d.box[2:], rot, flip)
            self.boxes.append((x + min(a[0], b[0]), y + min(a[1], b[1]), x + max(a[0], b[0]), y + max(a[1], b[1])))
        for p in self.pins:         # room for the supply symbols
            if (p.net, p.out) in TAP:
                self.boxes.append((p.x - 12, p.y - 24, p.x + 12, p.y - 1) if p.net == VDD else
                                  (p.x - 12, p.y + 1, p.x + 12, p.y + 18))
        self.place_ports(ports or {})
        self.texts = [self.size_text(d) for d in self.devs]
        self.route()
        self.name_nets()

    def extent(self):
        b = self.boxes
        return min(v[0] for v in b), min(v[1] for v in b), max(v[2] for v in b), max(v[3] for v in b)

    def place_ports(self, fixed):
        x0, y0, x1, y1 = self.extent()
        left, right = [], []
        self.port_at = {}
        for p in self.ports:
            if p in fixed:
                self.port_at[p] = fixed[p]
            else:
                (right if self.direction(p) == "opin" else left).append(p)
        for col, x in ((left, x0 - 120), (right, x1 + 150)):
            for i, p in enumerate(col):
                self.port_at[p] = (round(x / GRID) * GRID, round(y0 / GRID) * GRID + 30 * i)
        for p, (x, y) in self.port_at.items():
            if p in fixed:
                self.pins.append(Pin(p, x, y, (1 if self.direction(p) == "ipin" else -1, 0), None, p))

    def direction(self, p):
        return "iopin" if p in (VDD, VSS) else "opin" if p in self.outputs else "ipin"

    def size_text(self, d):
        x, y, rot, flip = d.at
        if d.sym.startswith("symbols/") and "fet" in d.sym:
            t = f"{d.par.get('m', 1)} x {d.par['w']} / {d.par['l']}"
            w = 5 * len(t)
            return (x - 30 - w, y - 20, x - 30, y + 24) if flip else (x + 30, y - 20, x + 30 + w, y + 24)
        if d.pins is RES:
            return x + 12, y - 26, x + 100, y + 28
        if d.sym in ("tg.sym", "tg_s.sym"):
            a, b = turn(8, -30, rot, flip), turn(52, -8, rot, flip)
            return x + min(a[0], b[0]), y + min(a[1], b[1]), x + max(a[0], b[0]), y + max(a[1], b[1])
        return (x, y, x, y)

    # --- wires
    def clear(self, net, segs, bodies=True):
        """None if the wire would touch another net, else its cost beyond the length"""
        cost = 0
        for s in segs:
            for p in self.pins:
                if p.net != net and on(p.at, s):
                    return None
            for other, t in self.wires:
                if other == net:
                    continue
                if any(on(e, s) for e in t) or any(on(e, t) for e in s):
                    return None
                if crosses(norm(*s), norm(*t)):
                    cost += 60
            x0, x1 = sorted((s[0][0], s[1][0]))
            y0, y1 = sorted((s[0][1], s[1][1]))
            for b in self.boxes if bodies else ():
                if x0 < b[2] and x1 > b[0] and y0 < b[3] and y1 > b[1]:
                    return None
            for b in self.texts:
                if x0 < b[2] and x1 > b[0] and y0 < b[3] and y1 > b[1]:
                    cost += 50
        return cost

    def paths(self, p, q):
        (x0, y0), (x1, y1) = p, q
        if x0 == x1 or y0 == y1:
            yield [p, q]
            for k in (-40, -20, 20, 40):
                yield [p, (x0 + k, y0), (x0 + k, y1), q] if x0 == x1 else [p, (x0, y0 + k), (x1, y0 + k), q]
            return
        yield [p, (x1, y0), q]
        yield [p, (x0, y1), q]
        for k in range(min(x0, x1) + GRID, max(x0, x1), GRID):
            yield [p, (k, y0), (k, y1), q]
        for k in range(min(y0, y1) + GRID, max(y0, y1), GRID):
            yield [p, (x0, k), (x1, k), q]

    def route(self):
        self.group = {p: {p} for p in self.pins}
        pairs = []
        for i, p in enumerate(self.pins):
            for q in self.pins[i + 1:]:
                if p.net == q.net:
                    d = abs(p.x - q.x) + abs(p.y - q.y)
                    reach = self.reaches.get(p.net, self.reach)
                    if p.net in (VDD, VSS):      # supplies: only a body tied to its own source
                        reach = 30 if p.owner is q.owner and {p.name, q.name} == {"s", "b"} else -1
                    if d <= reach:
                        bend = 0 if p.x == q.x or p.y == q.y else 40
                        pairs.append((d + bend, i, len(pairs), p, q))
        for d, _, _, p, q in sorted(pairs, key=lambda t: t[:3]):
            if q in self.group[p]:
                continue
            body = p.owner is q.owner and "b" in (p.name, q.name) and "s" in (p.name, q.name)
            best = None
            for path in self.paths(p.at, q.at):
                segs = [s for s in zip(path, path[1:]) if s[0] != s[1]]
                c = 0 if body and len(segs) == 1 else self.clear(p.net, segs)
                if c is None:
                    continue
                c += sum(abs(a[0] - b[0]) + abs(a[1] - b[1]) for a, b in segs) + 25 * (len(segs) - 1)
                if body:
                    c = 0
                if best is None or c < best[0]:
                    best = c, segs
            if best and best[0] <= max(1.6 * self.reaches.get(p.net, self.reach), 100):
                self.wires += [(p.net, s) for s in best[1]]
                g = self.group[p] | self.group[q]
                for r in g:
                    self.group[r] = g

    # --- names
    def name_nets(self):
        seen = set()
        taken = list(self.boxes) + [t for t in self.texts if t[0] != t[2]]
        taken += [(min(a[0], b[0]) - 2, min(a[1], b[1]) - 2, max(a[0], b[0]) + 2, max(a[1], b[1]) + 2)
                  for _, (a, b) in self.wires]
        for p in self.pins:
            g = self.group[p]
            if id(g) in seen or p in seen:
                continue
            seen.update(g)
            if any(q.owner is None for q in g):
                continue
            at = [q for q in g if (q.net, q.out) in TAP]
            if at:
                self.labels.append((p.net, at[0].at, "tap", 0, 0))
                continue
            if len(g) == 1 and p.name == "b" and p.owner.sym.startswith("symbols/") and p.out[0]:       # a bulk pin: small text beside it
                self.labels.append((p.net, p.at, "bulk", 0, int(p.out[0] < 0)))
                continue
            best = None
            w = 8 * len(p.net) + 12
            for q in sorted(g, key=lambda q: (q.x, q.y, q.name)):
                for side in (-1, 1):
                    for stub in (0, 10, 20, 30):
                        for dy in ((0, -10, -20) if q.out[0] else (0,) if stub else (0, 10 * q.out[1], 20 * q.out[1])):
                            if q.out[0] and q.out[0] != side:
                                continue
                            x, y = q.x + side * stub, q.y + dy
                            segs = [s for s in ((q.at, (q.x, y)), ((q.x, y), (x, y))) if s[0] != s[1]]
                            if self.clear(p.net, segs or [(q.at, q.at)], bodies=False) is None:
                                continue
                            box = (x - w, y - 8, x, y + 8) if side < 0 else (x, y - 8, x + w, y + 8)
                            c = 3 * sum(overlap(box, t) for t in taken) + stub + abs(dy)
                            if any(r is not q and r.net != q.net and box[0] <= r.x <= box[2] and box[1] <= r.y <= box[3]
                                   for r in self.pins):
                                c += 200
                            if best is None or c < best[0]:
                                best = c, (x, y), side, segs, box
            _, at, side, segs, box = best
            self.wires += [(p.net, s) for s in segs]
            self.labels.append((p.net, at, "pin", 0, int(side > 0)))
            taken.append(box)

    # --- file
    def text(self):
        out = ["v {xschem version=3.4.5 file_version=1.2}", "G {}", "K {}", "V {}", "S {}", "E {}"]
        x0, y0, _, _ = self.extent()
        out.append(f"T {{{self.title}}} {x0 - 120} {y0 - 170} 0 0 0.5 0.5 {{}}")
        out += [f"T {{{t}}} {x} {y} 0 0 0.3 0.3 {{layer=8}}" for x, y, t in self.notes]
        for net, (a, b) in self.wires:
            a, b = norm(a, b)
            out.append(f"N {a[0]} {a[1]} {b[0]} {b[1]} {{lab={net}}}")
        n = 0
        for p in self.ports:
            (x, y), d = self.port_at[p], self.direction(p)
            n += 1
            # the text of ipin is on its left, of iopin and opin on their right
            d = "lab_pin" if p in self.hidden else d      # a supply the symbol does not draw
            out.append(f"C {{{d}.sym}} {x} {y} 0 {int(d == 'iopin')} {{name=p{n} lab={p}}}")
        for d in self.devs:
            x, y, rot, flip = d.at
            out.append(f"C {{{d.sym}}} {x} {y} {rot} {flip} {{" + " ".join(f"{k}={v}" for k, v in d.attr.items()) + "}")
        for net, (x, y), kind, rot, flip in self.labels:
            n += 1
            sym = f"{net}_tap.sym" if kind == "tap" else "bulk.sym" if kind == "bulk" else "lab_pin.sym"
            out.append(f"C {{{sym}}} {x} {y} {rot} {flip} {{name=p{n} lab={net}}}")
        return "\n".join(out) + "\n"
