# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""Unsalicided resistor strings for gf180mcuD (Plan 2 Task 12).

    nodes = string(lay, "ppolyf_u_1k", x, y, n=22, w=2000, l=2785)

n identical strips side by side, joined end to end in Metal1 (a snake). The layers and
enclosures of one strip are those of the PDK's own Magic generator (gf180mcuD.tcl
ppolyf_u_1k_draw / pplus_u_draw). nodes[k] is the (x, y) centre of the Metal1 between strip
k-1 and strip k (nodes[0], nodes[n] = the two ends): the place for a via."""
from lay import CO, CO_SP, WIRE, snap

# body to: end of the strip, contact near edge; pitch = w + gap
KIND = {"ppolyf_u_1k": dict(head=610, co=320, gap=400),
        "ppolyf_u": dict(head=510, co=220, gap=800), "pplus_u": dict(head=630, co=340, gap=800)}


def string(lay, kind, x, y, n, w, l, horizontal=False):
    """(x, y) = lower left corner of strip 0. Strips run in y, or in x if horizontal; even
    nodes are at the near end (bottom / left), odd nodes at the far end."""
    k = KIND[kind]
    head, pitch = k["head"], w + k["gap"]

    def rect(layer, a0, b0, a1, b1):             # a across the strip, b along it
        lay.rect(layer, *((x + b0, y + a0, x + b1, y + a1) if horizontal
                          else (x + a0, y + b0, x + a1, y + b1)))

    end = l + 2 * head
    for i in range(n):
        a = i * pitch
        if kind == "pplus_u":
            rect("comp", a, 0, a + w, end)
            rect("pplus", a - 180, -180, a + w + 180, end + 180)
            rect("sab", a - 220, head, a + w + 220, head + l)
        else:
            rect("poly", a, 0, a + w, end)
            more = 0 if kind == "ppolyf_u" else 100
            rect("sab", a - 280, head - more, a + w + 280, head + l + more)
            if kind == "ppolyf_u":                   # doped all along
                rect("pplus", a - 300, -300, a + w + 300, end + 300)
            else:
                rect("pplus", a - 200, -200, a + w + 200, head)
                rect("pplus", a - 200, head + l, a + w + 200, end + 200)
                rect("hres", a - 400, -400, a + w + 400, end + 400)
        rect("res_mk", a, head, a + w, head + l)
        m = (w - 140 - CO) // (CO + CO_SP) + 1
        s = snap((w - m * CO - (m - 1) * CO_SP) / 2)
        for b in (head - k["co"] - CO, head + l + k["co"]):
            for j in range(m):
                c = a + s + j * (CO + CO_SP)
                rect("cont", c, b, c + CO, b + CO)
    nodes = []
    for i in range(n + 1):
        b = head - k["co"] - CO // 2 if i % 2 == 0 else head + l + k["co"] + CO // 2
        lo = max(i - 1, 0) * pitch
        hi = min(i, n - 1) * pitch + w
        rect("m1", lo + 10, b - WIRE // 2, hi - 10, b + WIRE // 2)
        c = snap((lo + hi) / 2)
        nodes.append((x + b, y + c) if horizontal else (x + c, y + b))
    return nodes


def size(kind, n, w, l):
    """(across, along) of the strips, without the implant and marker overhang."""
    return n * w + (n - 1) * KIND[kind]["gap"], l + 2 * KIND[kind]["head"]


class Strip:
    """One upright strip with lay.Block's interface, so lay.band() can place and wire it.
    nets = (bottom, top)."""
    pad = 0

    def __init__(self, kind, nets, w, l):
        self.kind, self.nets, self.w, self.l = kind, list(nets), w, l
        self.lo, self.hi = -200, size(kind, 1, w, l)[1] + 200

    def draw(self, lay, x0, y0, trunk):
        ends = string(lay, self.kind, x0, y0, 1, self.w, self.l)
        for net, (_, y) in zip(self.nets, ends):
            lay.stack("m1", "m3", trunk[net], y)
        return {net: [y] for net, (_, y) in zip(self.nets, ends)}
