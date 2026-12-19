# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""Scripted transistor layout for gf180mcuD, 3.3 V devices (Plan 2 Task 11).

The rule values and the guard-ring construction are adapted from layout/lay.py of
robertliu4/501-delta-sigma-adc-tapeout (Apache-2.0, see NOTICE); the device arrays and the
router are new. Integer nm on a 5 nm grid.

A Block is an array of identical-pitch transistor rows. Gate columns run straight through the
rows, so a column has one gate net, and end in a poly bar (Metal1 strap) at the bottom or top.
Even columns have their source on the left, odd columns on the right, so neighbours share a
diffusion; `breaks` lists the columns after which the diffusion is cut.

Each layer has one direction, so a wire can only meet another net at a via that was asked for:
  Metal1 vertical source / drain strips (and gate straps)
  Metal2 horizontal tracks over the transistors, one per net and row
  Metal3 vertical trunks, one per net and block
  Metal4 horizontal buses, one per net, across the cell
"""
import gdstk

LAYER = dict(nwell=21, comp=22, poly=30, pplus=31, nplus=32, cont=33,
             m1=34, v1=35, m2=36, v2=38, m3=42, v3=40, m4=46)
METALS = ("m1", "m2", "m3", "m4")
VIAS = ("v1", "v2", "v3")
CO, CO_SP, CO_EN, CO_GATE = 220, 250, 70, 150
COMP_CO = CO + 2 * CO_EN                   # narrowest COMP that takes a contact
E_END = CO_GATE + CO + CO_EN                # end diffusion: gate edge to COMP edge
E_IN = 2 * CO_GATE + CO                     # shared diffusion between two gates
COMP_SP, ENDCAP, POLY_SP, POLY_COMP = 280, 220, 240, 120
VIA, WIRE, SP = 260, 380, 280               # via, wire / via pad width, M2-M4 space
PITCH = WIRE + SP
STRIP = 340                                 # Metal1 over a contact column
BAR = ENDCAP + POLY_SP + 180                # COMP edge to gate-bar centre
IMP_TAP, RING, RING_GAP = 180, 360, 500


def snap(x):
    return int(round(x / 5)) * 5


class Layout:
    def __init__(self, name):
        self.lib = gdstk.Library()
        self.name = name
        self.cell = self.lib.new_cell(name)

    def rect(self, layer, x0, y0, x1, y1):
        x0, x1, y0, y1 = min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1)
        if any(v % 5 for v in (x0, y0, x1, y1)) or x0 == x1 or y0 == y1:
            raise ValueError(f"{layer}: off-grid or empty box {(x0, y0, x1, y1)}")
        self.cell.add(gdstk.rectangle((x0 / 1e3, y0 / 1e3), (x1 / 1e3, y1 / 1e3),
                                      layer=LAYER[layer]))

    def square(self, layer, x, y, size):
        self.rect(layer, x - size // 2, y - size // 2, x + size // 2, y + size // 2)

    def hwire(self, layer, x0, x1, y, w=WIRE):
        self.rect(layer, min(x0, x1) - WIRE // 2, y - w // 2, max(x0, x1) + WIRE // 2, y + w // 2)

    def vwire(self, layer, x, y0, y1):
        self.rect(layer, x - WIRE // 2, min(y0, y1) - WIRE // 2, x + WIRE // 2,
                  max(y0, y1) + WIRE // 2)

    def stack(self, lo, hi, x, y):
        """Vias from metal lo to metal hi with a pad on each metal."""
        a, b = METALS.index(lo), METALS.index(hi)
        for i in range(a, b + 1):
            self.square(METALS[i], x, y, WIRE)
        for i in range(a, b):
            self.square(VIAS[i], x, y, VIA)

    def contacts(self, x0, y0, x1, y1):
        """Contacts filling a COMP / poly box, centred, CO_EN from its edges."""
        def line(a, b):
            n = max(1, (b - a - 2 * CO_EN - CO) // (CO + CO_SP) + 1)
            s = snap((a + b - n * CO - (n - 1) * CO_SP) / 2)
            return [s + i * (CO + CO_SP) for i in range(n)]
        for x in line(x0, x1):
            for y in line(y0, y1):
                self.rect("cont", x, y, x + CO, y + CO)

    def label(self, text, metal, x, y):
        self.cell.add(gdstk.Label(text, (x / 1e3, y / 1e3), layer=LAYER[metal], texttype=10))

    def ring(self, kind, box, taps):
        """Implant and tap ring around box. kind "n": NMOS region, substrate taps; "p": PMOS
        region in its own Nwell, well taps. Returns (outer box, ring centre x left, right)."""
        dev, tap = ("nplus", "pplus") if kind == "n" else ("pplus", "nplus")
        x0, y0, x1, y1 = box
        i = (x0 - RING_GAP, y0 - RING_GAP, x1 + RING_GAP, y1 + RING_GAP)
        o = (i[0] - RING, i[1] - RING, i[2] + RING, i[3] + RING)
        e = (o[0] - IMP_TAP, o[1] - IMP_TAP, o[2] + IMP_TAP, o[3] + IMP_TAP)
        d = (i[0] + IMP_TAP, i[1] + IMP_TAP, i[2] - IMP_TAP, i[3] - IMP_TAP)
        self.rect(dev, *d)
        for a in ((e[0], e[1], e[2], d[1]), (e[0], d[3], e[2], e[3]),
                  (e[0], d[1], d[0], d[3]), (d[2], d[1], e[2], d[3])):
            self.rect(tap, *a)
        for h in ((o[0], o[1], o[2], i[1]), (o[0], i[3], o[2], o[3])):
            self.rect("comp", *h)
            self.contacts(*h)
            self.rect("m1", h[0] + 10, h[1] + 10, h[2] - 10, h[3] - 10)
        for v in ((o[0], i[1], i[0], i[3]), (i[2], i[1], o[2], i[3])):
            self.rect("comp", *v)
            self.contacts(v[0], v[1] + 200, v[2], v[3] - 200)
            self.rect("m1", v[0] + 10, v[1] - 10, v[2] - 10, v[3] + 10)
        if kind == "p":
            self.rect("nwell", *e)
        return e, (o[0] + RING // 2, o[2] - RING // 2)

    def write(self, path):
        self.lib.write_gds(path)


class Block:
    """rows: device name or None per column, bottom row first. dev: name -> (d, g, s, w, l)
    in nm. bars: gate net -> "b" / "t". Call draw() after setting the trunk x positions."""

    def __init__(self, rows, dev, breaks=(), bars=None, dummies=True):
        self.rows, self.dev, self.dummies = rows, dev, dummies
        used = [dev[u] for r in rows for u in r if u]
        self.l = used[0][4]
        assert {u[4] for u in used} == {self.l}, "one gate length per block"
        # a COMP widened for its contact must stay 0.1 um off the gate (PL.5a)
        self.cg = CO_GATE + (20 if min(u[3] for u in used) < COMP_CO else 0)
        self.e_end, self.e_in = self.cg + CO + CO_EN, 2 * self.cg + CO
        self.ncol = len(rows[0])
        self.gate = []
        for c in range(self.ncol):
            g = {dev[r[c]][1] for r in rows if r[c]}
            assert len(g) == 1, f"column {c} mixes gates {g}"
            self.gate.append(g.pop())
        self.bars = bars or {self.gate[0]: "b"}
        self.gx, x = [], self.e_end                     # left edge of every gate
        for c in range(self.ncol):
            self.gx.append(x)
            x += self.l + (2 * self.e_end + COMP_SP if c in breaks else self.e_in)
        self.breaks = set(breaks)
        self.w = x - self.e_in + self.e_end                  # COMP width
        # rows: bottom y, and the Metal2 track y of each net
        self.y, self.tracks, y = [], [], 0
        for row in rows:
            ds = [dev[u] for u in row if u]
            w = ds[0][3]
            assert {d[3] for d in ds} == {w}, "one width per row"
            nets = sorted({n for d in ds for n in (d[0], d[2])})
            span = (len(nets) - 1) * PITCH
            if span + WIRE + 20 <= w:              # tracks evenly over the transistor
                step = snap((w - WIRE - 20) / max(1, len(nets) - 1)) if len(nets) > 1 else 0
                step = min(step, 1500)
                y0 = snap((w - step * (len(nets) - 1)) / 2)
            else:                                  # narrow device: the strips reach up
                step, y0 = PITCH, WIRE // 2 + 10
            self.tracks.append({n: y + y0 + i * step for i, n in enumerate(nets)})
            self.y.append((y, w))
            y = max(y + w, max(self.tracks[-1].values()) + WIRE // 2) + COMP_SP
        self.h = y - COMP_SP
        self.lo = -(BAR + 180) if "b" in self.bars.values() else -ENDCAP
        self.hi = self.h + (BAR + 190 if "t" in self.bars.values() else ENDCAP)
        self.pad = min(self.l, 1000) + POLY_COMP if dummies else 0   # dummy poly at each end
        self.nets = sorted({n for t in self.tracks for n in t} | set(self.gate))

    def sides(self, row, c):
        """Nets left and right of the gate in column c."""
        d, _, s, *_ = self.dev[self.rows[row][c]]
        return (s, d) if c % 2 == 0 else (d, s)

    def draw(self, lay, x0, y0, trunk):
        """trunk: net -> x (absolute). Returns net -> [y] where its trunk is tapped."""
        taps = {n: [] for n in self.nets}
        for r, row in enumerate(self.rows):
            yb, w = self.y[r][0] + y0, self.y[r][1]
            tr = {n: y + y0 for n, y in self.tracks[r].items()}
            top = max([yb + w - 10] + [y + WIRE // 2 for y in tr.values()])
            at = {n: set() for n in tr}
            for c, u in enumerate(row):
                if not u:
                    continue
                gl, gr = x0 + self.gx[c], x0 + self.gx[c] + self.l
                left, right = self.sides(r, c)
                for side, net in ((-1, left), (1, right)):
                    n = c + side
                    cut = c in self.breaks if side > 0 else (c - 1) in self.breaks
                    end = cut or not 0 <= n < self.ncol or not row[n]
                    if not end:
                        assert self.sides(r, n)[0 if side > 0 else 1] == net, (r, c, net)
                    edge = gl if side < 0 else gr
                    far = edge + side * (self.e_end if end else self.e_in // 2)
                    if w >= COMP_CO:
                        lay.rect("comp", edge - side * 10, yb, far, yb + w)
                    else:                          # too narrow for a contact: widen beside it
                        near, d = edge + side * (self.cg - CO_EN), (COMP_CO - w) // 2
                        lay.rect("comp", edge - side * 10, yb, far, yb + w)
                        lay.rect("comp", near, yb - d, far, yb - d + COMP_CO)
                    at[net].add(edge + side * (self.cg + CO // 2))
                lay.rect("comp", gl, yb, gr, yb + w)
            for net, xs in at.items():
                for x in xs:
                    d = max(0, COMP_CO - w) // 2
                    lay.contacts(x - CO // 2 - CO_EN, yb - d, x + CO // 2 + CO_EN, yb + w + d)
                    lay.rect("m1", x - STRIP // 2, yb + 10, x + STRIP // 2, top)
                    lay.square("v1", x, tr[net], VIA)
                lay.hwire("m2", min(xs | {trunk[net]}), max(xs | {trunk[net]}), tr[net])
                lay.square("v2", trunk[net], tr[net], VIA)
                taps[net].append(tr[net])
        for c, g in enumerate(self.gate):
            gl, gr = x0 + self.gx[c], x0 + self.gx[c] + self.l
            live = [r for r in range(len(self.rows)) if self.rows[r][c]]
            lo = self.y[min(live)][0] - ENDCAP
            hi = sum(self.y[max(live)]) + ENDCAP
            if self.bars[g] == "b":
                lo = -BAR
            else:
                hi = self.h + BAR
            lay.rect("poly", gl, y0 + lo, gr, y0 + hi)
        for net, side in self.bars.items():
            y = y0 + (-BAR if side == "b" else self.h + BAR)
            xs = []
            for c, g in enumerate(self.gate):
                if g != net:
                    continue
                gl, gr = x0 + self.gx[c], x0 + self.gx[c] + self.l
                n = max(1, (self.l - 2 * CO_EN - CO) // (CO + CO_SP) + 1)
                s = snap((gl + gr - n * CO - (n - 1) * CO_SP) / 2) + CO // 2
                xs += [s + i * (CO + CO_SP) for i in range(n)]
            for x in xs:
                lay.square("cont", x, y, CO)
            lay.rect("poly", min(xs) - 180, y - 180, max(xs) + 180, y + 180)
            lay.hwire("m1", min(xs + [trunk[net]]), max(xs + [trunk[net]]), y)
            lay.stack("m1", "m3", trunk[net], y)
            taps[net].append(y)
        if self.dummies:
            l = self.pad - POLY_COMP
            for x in (x0 - self.pad, x0 + self.w + POLY_COMP):
                lay.rect("poly", x, y0 - ENDCAP, x + l, y0 + self.h + ENDCAP)
        return taps
