# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""Where every block of `adc_analog` sits (Plan 3 Task 3).

    box("XO1")        # (x0, y0, x1, y1) in um, tile coordinates
    pins("XO1")       # {pin: [(metal, polygon), ...]}: the labelled shapes, same coordinates

The macro is the strip of the tile left of the digital macro. Bottom to top: the guitar
buffer next to the analog pads, its ESD protection on the way to it; the first integrator's capacitors with the references and bias
beside them; its switches; OTA1; the second integrator with the comparator; the clocks. So the
signal climbs away from the pads and the clocks stay away from the input. Blocks are flipped
so that nets that must be short face each other: OTA1's inputs look down at its switches and
capacitors, OTA2's look up at its own.

PLACE gives nominal positions. The router's tracks are GRID apart, like the pins of most
blocks; snap() moves each block by less than half a track, so as many of its pins as possible
lie on tracks."""
import functools
import os
import sys

import gdstk

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "blocks")]
import analog_top  # noqa: E402
import bias_layout  # noqa: E402
import buf_layout  # noqa: E402
import clockgen  # noqa: E402
import clockgen_layout  # noqa: E402
import cmfb_layout  # noqa: E402
import comparator_layout  # noqa: E402
import decap_layout  # noqa: E402
import esd_layout  # noqa: E402
import modulator  # noqa: E402
import momcap  # noqa: E402
import ota_layout  # noqa: E402
import refs_layout  # noqa: E402
import switches_layout  # noqa: E402

GRID = 660                             # nm, = lay.PITCH
SIZE = (252.0, 325.36)                 # um: the strip, full tile height
CORE = (9.0, 11.0, 243.0, 320.4)       # blocks stay inside; the supply stripes are outside
METAL = {34: 1, 36: 2, 42: 3, 46: 4}   # GDS layer -> metal

_K2 = analog_top._S["ota2.scale"]

PLACE = {                              # instance: (x, y of the lower left corner, orientation)
    "XESD": (159.5, 1.5, "R0"),
    "XMX": (10.0, 13.0, "R0"),
    "XIN": (28.6, 11.5, "MY"),
    "XDEC0": (14.0, 46.0, "R0"),
    "XA1p": (14.0, 62.0, "R0"),
    "XA1n": (80.0, 62.0, "MY"),
    "XREF": (145.5, 62.0, "R0"),
    "XB": (150.0, 144.5, "MX"),
    "XDEC2": (12.0, 181.0, "R0"),
    "XS1": (70.3, 181.0, "MX"),
    "XP": (120.8, 181.0, "R0"),
    "XO1": (9.6, 213.0, "R180"),
    "XDEC3": (217.0, 214.0, "R0"),
    "XC1": (10.0, 247.0, "R0"),
    "XO2": (59.0, 247.0, "R0"),
    "XS2": (136.66, 247.0, "R0"),
    "XC2": (180.5, 262.0, "R0"),
    "XQ": (181.0, 246.0, "R0"),
    "XA2p": (10.0, 284.0, "R0"),
    "XA2n": (75.68, 284.0, "MY"),
    "XG": (138.86, 284.0, "R0"),
    "XD2p": (159.0, 246.5, "R0"),
    "XD2n": (159.0, 264.0, "MX"),
    "XDS": (94.0, 195.0, "R0"),
    "XH": (92.5, 182.0, "R0"),
    "XDEC1": (14.0, 307.0, "R0"),
    "XANT": (230.0, 247.0, "R0"),
}


def _drawn():
    """Drawn cell -> function that writes its GDS and returns (path, name of its top cell)."""
    out = {"refs": refs_layout.generate, "bias": bias_layout.generate,
           "esdin": esd_layout.generate,
           "cmp": comparator_layout.generate,
           "ota_fc": ota_layout.generate, modulator.OTA2: lambda: ota_layout.generate(_K2),
           "sc_cmfb": cmfb_layout.generate,
           modulator.CMFB2: lambda: cmfb_layout.generate(_K2),
           "clkgen": lambda: clockgen_layout.generate("clkgen"),
           "dacsel": lambda: clockgen_layout.generate("dacsel"),
           clockgen.CHOPGEN: lambda: clockgen_layout.generate(clockgen.CHOPGEN),
           clockgen.ANTENNA: lambda: clockgen_layout.generate(clockgen.ANTENNA),
           "swbank1": lambda: switches_layout.generate(1),
           "swbank2": lambda: switches_layout.generate(2),
           "momcap_int1": lambda: momcap.generate(momcap.UNIT_FF, 5, 5, momcap.INT1,
                                                  name="momcap_int1"),
           "momcap_int2": lambda: momcap.generate(momcap.UNIT_FF, 1, 5, momcap.INT2,
                                                  name="momcap_int2"),
           "momcap_cdac2": lambda: momcap.generate(momcap.CDAC2_FF, 1, 1, [["cdac2"]],
                                                   name="momcap_cdac2")}
    out |= {n: functools.partial(buf_layout.generate, n) for n in buf_layout.CELLS}
    out |= {f"decap_{c}x{r}": functools.partial(decap_layout.tile, c, r)
            for c, r in analog_top.DECAPS}
    return out


@functools.cache
def cell(name):
    """The drawn cell as a gdstk cell called `name`."""
    path, top = _drawn()[name]()
    c = next(c for c in gdstk.read_gds(path).cells if c.name == top)
    c.name = name
    return c


def transform(orient, at, size):
    """Function (x, y) -> placed point, for a cell whose box is (0, 0) .. size."""
    fx, fy = orient in ("MY", "R180"), orient in ("MX", "R180")
    return lambda x, y: (at[0] + (size[0] - x if fx else x), at[1] + (size[1] - y if fy else y))


@functools.cache
def _pins(name):
    """{pin: [(metal, polygon)]} in cell coordinates (nm, from the lower left of its box)."""
    c = cell(name)
    (x0, y0), _ = c.bounding_box()
    out = {}
    merged = {}
    for lb in c.labels:
        if lb.layer not in METAL:
            continue
        if lb.layer not in merged:
            merged[lb.layer] = gdstk.boolean(
                [p for p in c.get_polygons(depth=None) if (p.layer, p.datatype) == (lb.layer, 0)],
                [], "or", precision=1e-4)
        p = next(p for p in merged[lb.layer] if p.contain(lb.origin))
        out.setdefault(lb.text, []).append(
            (METAL[lb.layer], [(round((x - x0) * 1e3), round((y - y0) * 1e3)) for x, y in p.points]))
    return out


def _size(name):
    (x0, y0), (x1, y1) = cell(name).bounding_box()
    return round((x1 - x0) * 1e3), round((y1 - y0) * 1e3)


@functools.cache
def origin(inst):
    """Lower left corner in nm, moved by less than half a track so that the pins fit the grid."""
    name = analog_top.instances()[inst][0]
    x, y, orient = PLACE[inst]
    at, size = (round(x * 200) * 5, round(y * 200) * 5), _size(name)
    t = transform(orient, at, size)
    mid = {0: [], 1: []}                           # pin centres: x of Metal3, y of Metal2 / 4
    for pin, shapes in _pins(name).items():
        for metal, pts in shapes:
            if pin in ("vdd", "vss") or metal == 1:
                continue
            q = [t(*p) for p in pts]
            axis = max((0, 1), key=lambda a: (max(p[1 - a] for p in q) - min(p[1 - a] for p in q)))
            mid[axis].append((max(p[axis] for p in q) + min(p[axis] for p in q)) // 2)

    def best(values):
        def misses(d):
            off = [abs((v + d + GRID // 2) % GRID - GRID // 2) for v in values]
            return (sum(o > 20 for o in off), sum(off), abs(d))
        return min(range(-GRID // 2, GRID // 2, 5), key=misses) if values else 0
    return at[0] + best(mid[0]), at[1] + best(mid[1])


def box(inst):
    """(x0, y0, x1, y1) in um."""
    (x, y), (w, h) = origin(inst), _size(analog_top.instances()[inst][0])
    return x / 1e3, y / 1e3, (x + w) / 1e3, (y + h) / 1e3


def pins(inst):
    """{pin: [(metal, polygon in nm)]} in tile coordinates."""
    name = analog_top.instances()[inst][0]
    t = transform(PLACE[inst][2], origin(inst), _size(name))
    return {pin: [(m, [t(*p) for p in pts]) for m, pts in shapes]
            for pin, shapes in _pins(name).items()}


VIA = {35: (1, 2), 38: (2, 3), 40: (3, 4)}     # GDS layer -> the metals it joins


@functools.cache
def _metal(name):
    """Every Metal1-4 polygon of the cell as (pin or None, metal, polygon), cell coordinates:
    the pin whose label it carries, directly or through vias."""
    c = cell(name)
    (x0, y0), _ = c.bounding_box()
    flat = {}
    for p in c.get_polygons(depth=None):
        if p.datatype == 0 and (p.layer in METAL or p.layer in VIA):
            flat.setdefault(p.layer, []).append(p)
    items = [(METAL[k], p) for k in METAL if k in flat
             for p in gdstk.boolean(flat[k], [], "or", precision=1e-4)]
    bins = {}
    for i, (m, p) in enumerate(items):
        (a, b), (c1, d) = p.bounding_box()
        for u in range(int(a // 5), int(c1 // 5) + 1):
            for v in range(int(b // 5), int(d // 5) + 1):
                bins.setdefault((m, u, v), []).append(i)
    parent = list(range(len(items)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    def at(m, q):
        return next((i for i in bins.get((m, int(q[0] // 5), int(q[1] // 5)), ())
                     if items[i][1].contain(q)), None)
    for k, (lo, hi) in VIA.items():
        for v in flat.get(k, ()):
            (a, b), (c1, d) = v.bounding_box()
            q = ((a + c1) / 2, (b + d) / 2)
            i, j = at(lo, q), at(hi, q)
            if i is not None and j is not None:
                parent[find(i)] = find(j)
    owner = {}
    for lb in c.labels:
        if lb.layer in METAL:
            owner[find(at(METAL[lb.layer], lb.origin))] = lb.text
    return [(owner.get(find(i)), m,
             [(round((x - x0) * 1e3), round((y - y0) * 1e3)) for x, y in p.points])
            for i, (m, p) in enumerate(items)]


def metal(inst):
    """[(pin or None, metal, polygon in nm)]: all Metal1-4 of a block, tile coordinates."""
    name = analog_top.instances()[inst][0]
    t = transform(PLACE[inst][2], origin(inst), _size(name))
    return [(pin, m, [t(*p) for p in pts]) for pin, m, pts in _metal(name)]


@functools.cache
def _vias(name):
    c = cell(name)
    (x0, y0), _ = c.bounding_box()
    return [(f"v{VIA[p.layer][0]}", [(round((x - x0) * 1e3), round((y - y0) * 1e3))
                                     for x, y in p.bounding_box()])
            for p in c.get_polygons(depth=None) if p.layer in VIA and p.datatype == 0]


def vias(inst):
    """[("v1".."v3", box in nm)] of a block, tile coordinates."""
    name = analog_top.instances()[inst][0]
    t = transform(PLACE[inst][2], origin(inst), _size(name))
    out = []
    for v, (a, b) in _vias(name):
        (xa, ya), (xb, yb) = t(*a), t(*b)
        out.append((v, (min(xa, xb), min(ya, yb), max(xa, xb), max(ya, yb))))
    return out


def reference(inst):
    """The gdstk reference that puts the block there."""
    name, orient = analog_top.instances()[inst][0], PLACE[inst][2]
    c = cell(name)
    (x0, y0), (x1, y1) = c.bounding_box()
    (x, y) = (v / 1e3 for v in origin(inst))
    fx, fy = orient in ("MY", "R180"), orient in ("MX", "R180")
    # gdstk mirrors about the x axis first, then turns
    return gdstk.Reference(c, (round(x + (x1 if fx else -x0), 4), round(y + (y1 if fy else -y0), 4)),
                           rotation=3.141592653589793 if fx else 0, x_reflection=fx != fy)


def library(top):
    """A library with `top` and every cell it needs."""
    lib = gdstk.Library()
    have = {}
    for c in [top, *top.dependencies(True)]:
        if c.name not in have:
            have[c.name] = c
            lib.add(c)
        elif have[c.name] is not c:                # the same unit cell out of another block's file
            a, b = ([(p.layer, p.datatype, p.points.tolist()) for p in q.get_polygons()]
                    for q in (have[c.name], c))
            if sorted(a) != sorted(b):
                raise ValueError(f"two different cells {c.name}")
    return lib


def generate():
    """Blocks only, no wiring: build/layout/floorplan.gds."""
    top = gdstk.Cell("floorplan")
    top.add(*(reference(i) for i in PLACE))
    path = os.path.join(momcap.OUT, "floorplan.gds")
    library(top).write_gds(path)
    return path, "floorplan"


def picture(path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(9, 11))
    for inst in PLACE:
        x0, y0, x1, y1 = box(inst)
        ax.add_patch(plt.Rectangle((x0, y0), x1 - x0, y1 - y0, fc="#dbe7f4", ec="#34506b"))
        ax.text((x0 + x1) / 2, (y0 + y1) / 2,
                f"{inst}\n{analog_top.instances()[inst][0]}", ha="center", va="center", fontsize=6)
        for pin, shapes in pins(inst).items():
            for _, pts in shapes:
                ax.plot(sum(p[0] for p in pts) / len(pts) / 1e3,
                        sum(p[1] for p in pts) / len(pts) / 1e3, ".", ms=2, color="#b0413e")
    ax.set(xlim=(0, SIZE[0]), ylim=(0, SIZE[1]), aspect="equal", xlabel="µm", ylabel="µm",
           title="adc_analog floorplan (dots: pins)")
    fig.savefig(path, dpi=130, bbox_inches="tight")


if __name__ == "__main__":
    print(*generate())
    picture(os.path.join(os.path.dirname(HERE), "results", "floorplan.png"))
