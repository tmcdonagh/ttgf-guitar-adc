# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""No via or wire of the amplifiers and buffers carries more DC than the PDK allows."""
import os
import sys

import gdstk

HERE = os.path.dirname(os.path.abspath(__file__))
ANALOG = os.path.dirname(HERE)
sys.path[:0] = [HERE, ANALOG, os.path.join(ANALOG, "blocks")]
import bias_layout  # noqa: E402
import buf_layout  # noqa: E402
import em  # noqa: E402
import ota_layout  # noqa: E402


def test_current_density():
    def probe(r):
        return r[0] == "probebuf" or r[2] == "ibn_probebuf"
    rows = [r for r in em.loads(em.HOT) if not probe(r)]
    rows += [r for r in em.loads(em.ROOM) if probe(r) and r[:3] not in em.PROBE]
    assert len(rows) > 50
    assert not [r for r in rows if max(r[3], r[4]) / r[5] > em.VIA_UA or r[4] > em.WIRE_UA]


def test_wide_trunks_are_drawn():
    """Each wide trunk has its vias to the bus: count them in the GDS."""
    for (path, name), wide in ((bias_layout.generate(), bias_layout.WIDE),
                               (ota_layout.generate(1.0), ota_layout.WIDE[1.0]),
                               *((buf_layout.generate(n), buf_layout.CELLS[n]["wide"])
                                 for n in ("inbuf", "probebuf"))):
        cell = next(c for c in gdstk.read_gds(path).cells if c.name == name)
        polys = cell.get_polygons(depth=0)
        box = {k: [p.bounding_box() for p in polys if (p.layer, p.datatype) == (k, 0)]
               for k in (40, 42)}
        got = []
        for a, b in box[42]:                                    # Metal3 wires wider than minimum
            n = round((b[0] - a[0] - 0.38) / 0.66) + 1
            if n > 1 and b[1] - a[1] > 0.4:
                got.append((n, sum(a[0] <= v[0] and w[0] <= b[0] and a[1] <= v[1] and w[1] <= b[1]
                                   for v, w in box[40])))
        assert sorted(n for n, _ in got) == sorted(wide.values()), name
        assert all(v >= n for n, v in got), (name, got)
