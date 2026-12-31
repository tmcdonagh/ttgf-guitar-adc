# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""Layout of esdin, the second-stage ESD protection of ua[0].

    gds, cell = generate()

Left to right: the N+ diode in its substrate tap ring, the P+ diode in its Nwell with a tap ring,
the series resistor. One Metal2 plate joins both diodes and the resistor, so the current of a
strike does not pass a narrow wire. `in` is its left end, `pad` the resistor's right end; the
supply pins are Metal4 bars on the rings."""
import os

import esd
from lay import IMP_TAP, PITCH, RING, RING_GAP, WIRE, Layout, snap
from momcap import OUT
from resistor import string

EDGE = RING_GAP + RING + IMP_TAP
GAP_Y = 600                            # between the strips


def _via_row(lay, layer, x0, x1, y, pitch=PITCH):
    n = (x1 - x0 - WIRE) // pitch + 1
    s = snap((x0 + x1 - (n - 1) * pitch) / 2)
    for i in range(n):
        lay.square(layer, s + i * pitch, y, 260)


def generate():
    """Write the GDS; returns (path, "esdin")."""
    lay = Layout(esd.NAME)
    w, l, n = (round(v) for v in (esd.D_W * 1e3, esd.D_L * 1e3, esd.STRIPS))
    h = n * w + (n - 1) * GAP_Y
    x, left = EDGE, None
    for kind, pin in (("n", "vss"), ("p", "vdd")):
        outer, _ = lay.ring(kind, (x, 0, x + l, h), None)
        left = outer[0] if left is None else left
        for i in range(n):
            y = i * (w + GAP_Y)
            lay.rect("comp", x, y, x + l, y + w)
            lay.contacts(x, y, x + l, y + w)
            lay.rect("m1", x + 10, y + 10, x + l - 10, y + w - 10)
            lay.rect("diode_mk", x, y, x + l, y + w)
            for yy in (y + w // 2 - PITCH // 2, y + w // 2 + PITCH // 2):
                _via_row(lay, "v1", x, x + l, yy)
        # the supply pin: a bar over the ring's upper side
        y = outer[3] - IMP_TAP - RING // 2
        for a, b in (("v1", "m2"), ("v2", "m3"), ("v3", "m4")):
            _via_row(lay, a, x, x + l, y)
            lay.hwire(b, x + WIRE // 2, x + l - WIRE // 2, y)
        lay.label(pin, "m4", x + l // 2, y)
        x = outer[2] + EDGE + (1600 if kind == "n" else 0)      # well to N+ and taps
    rw, rl = round(esd.R_W * 1e3), round(esd.R_L * 1e3)
    x0, y0 = outer[2] + 1000, snap((h - rw) / 2)
    (xa, _), (xb, _) = string(lay, "ppolyf_u", x0, y0, 1, rw, rl, horizontal=True)
    k = (rw - WIRE) // PITCH + 1
    ys = [snap(y0 + rw / 2 - (k - 1) * PITCH / 2) + i * PITCH for i in range(k)]
    for xx in (xa, xb):
        for y in ys:
            lay.square("v1", xx, y, 260)
        lay.rect("m2", xx - WIRE // 2, y0 + 10, xx + WIRE // 2, y0 + rw - 10)
    lay.rect("m2", left, 0, xa + WIRE // 2, h)
    lay.label("in", "m2", left + 200, h // 2)
    lay.label("pad", "m2", xb, h // 2)
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, f"{esd.NAME}.gds")
    lay.write(path)
    return path, esd.NAME


if __name__ == "__main__":
    print(generate())
