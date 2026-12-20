# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""Maze router on Metal2 - Metal4 (Plan 3 Task 4). Integer nm.

    nets = {"a": Net(pins=[[(3, polygon)], [(2, polygon)]], kind="quiet"), ...}
    out = route((x0, y0, x1, y1), shapes, nets)       # {"a": [(2, box), ("v2", box), ...]}

shapes are (metal, polygon) of everything that is already there, the pins' own metal
excepted. vias are the ("v1".."v3", box) already there: a new via keeps VIA_SPACE from them, on
its own net too. Each pin is a list of shapes that are already connected with each other. Wires are
0.38 um wide on a 0.66 um grid, so wires on neighbouring tracks keep the minimum 0.28 um;
Metal2 and Metal4 prefer x, Metal3 prefers y. Pins need not be on the grid: an access is a
via or an overlap on the pin, plus a patch from there to the nearest grid node.

kind: "quiet" and "noisy" nets avoid each other's neighbourhood, at the price of a detour.
regions: (x0, y0, x1, y1, cost for quiet and plain nets, cost for noisy nets) per node.

The search is in router.cpp, compiled on first use."""
import ctypes
import os
import subprocess
from dataclasses import dataclass

import gdstk
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(os.path.dirname(os.path.dirname(HERE)), "build", "layout")
GRID, WIRE, SPACE, VIA, VIA_SPACE = 660, 380, 280, 260, 260
H, CLEAR = WIRE // 2, WIRE // 2 + SPACE
KINDS = {"plain": 0, "quiet": 1, "noisy": 2}
BIN = 5000
NARROW = 300                           # narrower pin metal (MOM fingers) takes no via


class Unroutable(RuntimeError):
    pass


@dataclass
class Net:
    pins: list
    kind: str = "plain"
    metal: tuple = ()                  # more shapes of the net: no obstacle, but no access


def rects(poly):
    """A Manhattan polygon cut into boxes (a bounding box if it has slanted edges)."""
    pts = [tuple(int(round(v)) for v in p) for p in poly]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    if len(pts) == 4 or any(a[0] != b[0] and a[1] != b[1]
                            for a, b in zip(pts, pts[1:] + pts[:1])):
        return [(min(xs), min(ys), max(xs), max(ys))]
    edges = [(a[0], min(a[1], b[1]), max(a[1], b[1]))
             for a, b in zip(pts, pts[1:] + pts[:1]) if a[0] == b[0]]
    out, yy = [], sorted(set(ys))
    for y0, y1 in zip(yy, yy[1:]):
        cut = sorted(x for x, lo, hi in edges if lo <= y0 and hi >= y1)
        for x0, x1 in zip(cut[::2], cut[1::2]):
            if x0 == x1:
                continue
            if out and (last := next((i for i in range(len(out) - 1, max(-1, len(out) - 40), -1)
                                      if out[i][0] == x0 and out[i][2] == x1 and out[i][3] == y0),
                                     None)) is not None:
                out[last] = (x0, out[last][1], x1, y1)
            else:
                out.append((x0, y0, x1, y1))
    return out


def _poly(box):
    x0, y0, x1, y1 = box
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def merge(shapes):
    """{metal: merged polygons (nm)}."""
    out = {}
    for m in {s[0] for s in shapes}:
        polys = [gdstk.Polygon(_poly(b) if len(b) == 4 and not hasattr(b[0], "__len__") else b)
                 for k, b in shapes if k == m]
        out[m] = [p.points.tolist() for p in gdstk.boolean(polys, [], "or", precision=1e-2)]
    return out


def near(a, b, space):
    """Any two polygons of a and b closer than space (nm)?"""
    for p in (r for q in a for r in rects(q)):
        for q in (r for q in b for r in rects(q)):
            dx, dy = max(p[0] - q[2], q[0] - p[2], 0), max(p[1] - q[3], q[1] - p[3], 0)
            if (dx * dx + dy * dy) < space * space:
                return True
    return False


def pieces(shapes, pins=()):
    """Connected pieces of a routed net, its pins included (boxes joined by overlap and vias)."""
    items = [(m, [b]) for m, b in shapes]
    for pin in pins:
        items.append(("pin", [(m, r) for m, poly in pin for r in rects(poly)]))
    parent = list(range(len(items)))

    def find(i):
        while parent[i] != i:
            i = parent[i]
        return i

    def parts(m, bs):
        if m == "pin":
            return bs
        if isinstance(m, str):
            return [(int(m[1]), bs[0]), (int(m[1]) + 1, bs[0])]
        return [(m, bs[0])]
    flat = [parts(*it) for it in items]
    for i in range(len(items)):
        for j in range(i):
            if any(a[0] == b[0] and a[1][0] < b[1][2] and b[1][0] < a[1][2]
                   and a[1][1] < b[1][3] and b[1][1] < a[1][3] for a in flat[i] for b in flat[j]):
                parent[find(i)] = find(j)
    return len({find(i) for i in range(len(items))})


def length(shapes):
    """Wire length in nm."""
    return sum(max(b[2] - b[0], b[3] - b[1]) - WIRE for m, b in shapes if not isinstance(m, str))


def nodes(shapes):
    """(metal, x, y) of every grid node a net's wires cover."""
    out = set()
    for m, (x0, y0, x1, y1) in ((m, b) for m, b in shapes if not isinstance(m, str)):
        for x in range(-(-x0 // GRID) * GRID, x1 + 1, GRID):
            for y in range(-(-y0 // GRID) * GRID, y1 + 1, GRID):
                out.add((m, x, y))
    return out


def _core():
    src, so = os.path.join(HERE, "router.cpp"), os.path.join(BUILD, "router.so")
    if not os.path.exists(so) or os.path.getmtime(so) < os.path.getmtime(src):
        os.makedirs(BUILD, exist_ok=True)
        subprocess.run(["g++", "-std=c++17", "-O2", "-shared", "-fPIC", "-o", so + ".tmp", src],
                       check=True)
        os.replace(so + ".tmp", so)
    return ctypes.CDLL(so).route_core


class _Bins:
    """Boxes of one metal, with their net id, found by place."""

    def __init__(self):
        self.bins = {}

    def add(self, box, net):
        for i in range(box[0] // BIN, box[2] // BIN + 1):
            for j in range(box[1] // BIN, box[3] // BIN + 1):
                self.bins.setdefault((i, j), []).append((box, net))

    def hits(self, box, net, space):
        """Does box come closer than space to a shape of another net?"""
        x0, y0, x1, y1 = box[0] - space, box[1] - space, box[2] + space, box[3] + space
        return any(n != net and b[0] < x1 and x0 < b[2] and b[1] < y1 and y0 < b[3]
                   for i in range(x0 // BIN, x1 // BIN + 1) for j in range(y0 // BIN, y1 // BIN + 1)
                   for b, n in self.bins.get((i, j), ()))


def _clamp(v, lo, hi):
    return (lo + hi) // 2 if lo > hi else max(lo, min(hi, v))


def _via(x, y):
    return x - VIA // 2, y - VIA // 2, x + VIA // 2, y + VIA // 2


def _close_vias(result, used):
    """The accesses whose via lies beside, not on, another via of the same net."""
    bad = []
    for k, draw in used:
        for v, a in draw:
            if isinstance(v, str) and any(
                    v == w and a != b and a[0] < b[2] + VIA_SPACE and b[0] < a[2] + VIA_SPACE
                    and a[1] < b[3] + VIA_SPACE and b[1] < a[3] + VIA_SPACE for w, b in result[k]):
                bad.append(draw)
    return bad[:1]


def route(area, shapes, nets, vias=(), layers=(2, 3, 4), regions=(), rounds=60, wrong_way=2.5,
          via_cost=3.0, kind_cost=3.0, log=None):
    if tuple(layers) not in ((2,), (2, 3), (2, 3, 4)):
        raise ValueError(f"layers {layers}")
    gx0, gy0 = -(-area[0] // GRID), -(-area[1] // GRID)
    nx, ny, nl = area[2] // GRID - gx0 + 1, area[3] // GRID - gy0 + 1, len(layers)
    names = list(nets)
    owner = np.full((nl, ny, nx), -1, dtype=np.int32)
    bins = {m: _Bins() for m in (1, 2, 3, 4, "v1", "v2", "v3")}
    no_via = np.zeros((nl, ny, nx), dtype=np.uint8)        # [l]: between layers l and l + 1

    def span(lo, hi, clear, first, n):
        """Grid indices strictly inside (lo - clear, hi + clear)."""
        a = (lo - clear) // GRID + 1 - first
        b = -(-(hi + clear) // GRID) - 1 - first
        return max(a, 0), min(b, n - 1)

    def paint(m, box, net):
        bins[m].add(box, net)
        if m in layers:
            ax, bx = span(box[0], box[2], CLEAR, gx0, nx)
            ay, by = span(box[1], box[3], CLEAR, gy0, ny)
            if ax <= bx and ay <= by:
                s = owner[m - 2, ay:by + 1, ax:bx + 1]
                s[(s != -1) & (s != net)] = -2
                s[s == -1] = net
    for m, poly in shapes:
        for b in rects(poly):
            paint(m, b, -2)
    for v, b in vias:
        bins[v].add(b, -2)
        if int(v[1]) in layers:
            ax, bx = span(b[0], b[2], VIA // 2 + VIA_SPACE, gx0, nx)
            ay, by = span(b[1], b[3], VIA // 2 + VIA_SPACE, gy0, ny)
            no_via[int(v[1]) - 2, ay:by + 1, ax:bx + 1] = 1
    for i, k in enumerate(names):
        for pin in nets[k].pins:
            for m, poly in pin:
                for b in rects(poly):
                    paint(m, b, i)
        for m, poly in nets[k].metal:
            for b in rects(poly):
                paint(m, b, i)

    # ---- accesses: (net, pin, node, cost, occupied nodes, shapes to draw)
    acc = []

    def access(i, ip, m, box):
        """Everything from one box of a pin."""
        ax, bx = span(box[0], box[2], H, gx0, nx)
        ay, by = span(box[1], box[3], H, gy0, ny)
        half = [min(H, (box[2] - box[0]) // 2), min(H, (box[3] - box[1]) // 2)]
        for iy in range(ay, by + 1):
            for ix in range(ax, bx + 1):
                X, Y = (ix + gx0) * GRID, (iy + gy0) * GRID
                px = _clamp(X, box[0] + half[0], box[2] - half[0])
                py = _clamp(Y, box[1] + half[1], box[3] - half[1])
                if abs(px - X) > GRID // 2 or abs(py - Y) > GRID // 2:
                    continue
                off = abs(px - X) + abs(py - Y)
                pad = (px - H, py - H, px + H, py + H)
                patch = (min(px, X) - H, min(py, Y) - H, max(px, X) + H, max(py, Y) + H)
                for to in (m, m + 1, m - 1):
                    if to not in layers or owner[to - 2, iy, ix] not in (-1, i):
                        continue
                    draw = [(to, patch)]
                    if to != m:
                        v = min(m, to)
                        if bins[m].hits(pad, i, SPACE) or \
                                bins[f"v{v}"].hits(_via(px, py), i, VIA_SPACE):
                            continue
                        draw += [(m, pad), (f"v{v}", _via(px, py))]
                    if off and bins[to].hits(patch, i, SPACE):
                        continue
                    ox0, ox1 = span(patch[0], patch[2], CLEAR, gx0, nx)
                    oy0, oy1 = span(patch[1], patch[3], CLEAR, gy0, ny)
                    occ = [(to - 2) * nx * ny + jy * nx + jx for jy in range(oy0, oy1 + 1)
                           for jx in range(ox0, ox1 + 1)]
                    acc.append((i, ip, (to - 2) * nx * ny + iy * nx + ix,
                                (0 if to == m else via_cost) + off / GRID, occ, draw))
    for i, k in enumerate(names):
        for ip, pin in enumerate(nets[k].pins):
            n0 = len(acc)
            for m, poly in pin:
                for b in rects(poly):
                    if min(b[2] - b[0], b[3] - b[1]) >= NARROW:
                        access(i, ip, m, b)
            if len(acc) == n0 and len(nets[k].pins) > 1:
                raise Unroutable(f"{k}: pin {ip} at {pin[0][1][0]} cannot be reached")

    def search():
        extra = np.zeros((2, nl, ny, nx), dtype=np.float32)
        for x0, y0, x1, y1, calm, noisy in regions:
            ax, bx = span(x0, x1, 0, gx0, nx)
            ay, by = span(y0, y1, 0, gy0, ny)
            extra[0, :, ay:by + 1, ax:bx + 1] += calm
            extra[1, :, ay:by + 1, ax:bx + 1] += noisy

        def ints(v):
            a = np.asarray(v, dtype=np.int32)
            return a, a.ctypes.data_as(ctypes.POINTER(ctypes.c_int32))

        def floats(v):
            a = np.ascontiguousarray(v, dtype=np.float32)
            return a, a.ctypes.data_as(ctypes.POINTER(ctypes.c_float))
        flat = np.ascontiguousarray(no_via)
        keep = [ints(owner.ravel()), (flat, flat.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8))),
                floats(extra.ravel()), ints([KINDS[nets[k].kind] for k in names]),
                ints([len(nets[k].pins) for k in names]), ints([a[0] for a in acc]),
                ints([a[1] for a in acc]), ints([a[2] for a in acc]), floats([a[3] for a in acc]),
                ints(np.cumsum([0] + [len(a[4]) for a in acc])), ints([n for a in acc for n in a[4]])]
        size = 3 * 400000
        out = np.zeros(size, dtype=np.int32)
        n_out, info = ctypes.c_int32(0), ctypes.c_int32(0)
        p = [k[1] for k in keep]
        f = ctypes.c_float
        rc = _core()(nx, ny, nl, p[0], p[1], p[2], len(names), p[3], p[4], len(acc), p[5], p[6], p[7],
                     p[8], p[9], p[10], rounds, f(wrong_way), f(via_cost), f(kind_cost), size,
                     out.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)), ctypes.byref(n_out),
                     ctypes.byref(info))

        def place(n):
            return n // (nx * ny) + 2, (n % nx + gx0) * GRID, (n // nx % ny + gy0) * GRID
        if rc == 1:
            raise Unroutable(f"{names[info.value]}: walled in")
        if rc == 2:
            where = [place(int(n)) for n in out[:n_out.value]][:12]
            raise Unroutable(f"{names[info.value]}: no room after {rounds} rounds, e.g. at {where}")
        if rc:
            raise RuntimeError(f"route_core: {rc}")
        if log:
            log(f"routed {len(names)} nets in {info.value} rounds")

        result = {k: [] for k in names}
        runs = {}
        for i, a, b in out[:3 * n_out.value].reshape(-1, 3).tolist():
            k = names[i]
            if a < 0:
                result[k] += acc[b][5]
                used.append((k, acc[b][5]))
                continue
            (ma, xa, ya), (mb, xb, yb) = place(a), place(b)
            if ma != mb:
                result[k] += [(m, (xa - H, ya - H, xa + H, ya + H)) for m in (ma, mb)]
                result[k].append((f"v{min(ma, mb)}", _via(xa, ya)))
            elif xa == xb:
                runs.setdefault((k, ma, "y", xa), set()).add(min(ya, yb))
            else:
                runs.setdefault((k, ma, "x", ya), set()).add(min(xa, xb))
        for (k, m, axis, c), starts in runs.items():       # unit steps joined into straight wires
            s = sorted(starts)
            lo = s[0]
            for u, w in zip(s, s[1:] + [None]):
                if w != u + GRID:
                    hi = u + GRID
                    result[k].append((m, (lo - H, c - H, hi + H, c + H) if axis == "x"
                                      else (c - H, lo - H, c + H, hi + H)))
                    lo = w
        return {k: sorted(set(v), key=str) for k, v in result.items()}

    for _ in range(20):
        used = []
        result = search()
        bad = _close_vias(result, used)
        if not bad:
            return result
        acc = [a for a in acc if a[5] not in bad]
    raise Unroutable("vias of one net keep landing side by side")
