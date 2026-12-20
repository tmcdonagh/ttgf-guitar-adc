# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""Metal-finger (MOM) capacitors on Metal1-Metal4 (Plan 2 Task 10).

    gds, cell = generate(125, 5, 5, INT1)      # common-centroid array
    caps = extract(gds, cell)                  # {frozenset((net, net)): fF}, Magic

Unit: vertical fingers at minimum pitch on all four metals. Plate `a` hangs on the south
bus, plate `b` on the north bus; the fingers swap plates from one metal to the next, so
there is coupling sideways and up/down. The buses are stitched with vias. A unit's value is
set by its finger length only, so every unit of an array has the same width.

Array: each row of units has a routing channel below it (plate a) and above it (plate b),
one Metal3 track per net; Metal2 stubs drop from each unit to its track, and Metal2 trunks
join the rows (a on the left, b on the right). Assignment entries name the capacitor
("cs" -> nets cs_a, cs_b); "-" is a dummy, all its metal on the net `dum`. dummies=True adds
a narrow dummy at both ends of every row, so no unit sees an open edge.

Values are Magic extraction. Metal5 is forbidden in a TT GF tile, so nothing uses it.
Dimensions are integer nm on a 10 nm grid.
"""
import os
import re
import subprocess
import sys
from collections import Counter, defaultdict

import gdstk

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(REPO, "build", "layout")
RESULTS = os.path.join(REPO, "analog", "results", "momcap.txt")

M = {1: 34, 2: 36, 3: 42, 4: 46}     # metal n -> GDS layer (labels: datatype 10)
V = {1: 35, 2: 38, 3: 40}            # via n joins metal n and n + 1
W, SP = 280, 280                     # finger width, spacing (M2.1, M2.2a; M4 0.23 / 0.28)
P = W + SP
BUS, VIA = 400, 260                  # bus height / stub width; via size
NF, NF_DUM = 18, 4                   # fingers per unit / per edge dummy
TRK = BUS + SP                       # track and trunk pitch
GAP_X = 600                          # between units in a row

FF_PER_UM, FF_END = 8.275, 2.45      # extracted fF per um of finger overlap, and at the finger
                                     # ends (NF fingers; fit to 7.5, 15.6 and 31.3 um)
UNIT_FF = 125.0                      # the largest value that divides Cs, Ci, Cdac, Cs2, Ci2
UNIT = 125.0                         # extracted fF of one UNIT_FF unit

_I, _S, _D, _X = "ci", "cs", "cdac", "-"
INT1 = [[_I, _I, _D, _I, _I],        # 4 cs, 16 ci, 3 cdac, 2 spare: all centred on (2, 2)
        [_I, _S, _I, _S, _I],
        [_X, _I, _D, _I, _X],
        [_I, _S, _I, _S, _I],
        [_I, _I, _D, _I, _I]]

INT2 = [["ci2", "ci2", "cs2", "ci2", "ci2"]]
CDAC2_FF = 46.875                    # 3/8 of a unit: its own short cell, so it only matches roughly


def _overlap(unit_ff, gaps=NF - 1):
    k = gaps / (NF - 1)
    return round((unit_ff - k * FF_END) / (k * FF_PER_UM) * 100) * 10


def _size(unit_ff, nf=NF, gaps=NF - 1):
    return nf * P - SP, _overlap(unit_ff, gaps) + 2 * (BUS + SP)


def unit_size(unit_ff):
    """(width, height) of one unit in um."""
    w, h = _size(unit_ff)
    return w / 1e3, h / 1e3


def _rect(cell, layer, x0, y0, x1, y1):
    cell.add(gdstk.rectangle((x0 / 1e3, y0 / 1e3), (x1 / 1e3, y1 / 1e3), layer=layer))


def _via(cell, n, x, y):
    _rect(cell, V[n], x - VIA // 2, y - VIA // 2, x + VIA // 2, y + VIA // 2)


def _label(cell, text, metal, x, y):
    cell.add(gdstk.Label(text, (x / 1e3, y / 1e3), layer=M[metal], texttype=10))


def _unit(lib, unit_ff, nf, dummy, gaps=NF - 1):
    """Finger cell; gaps (finger gaps of the real unit) sets the length. dummy: every finger spans both buses, so the cell is one net."""
    c = lib.new_cell(f"momcap_{'d' if dummy else 'u'}{round(unit_ff * 1000)}_{nf}")
    w, h = _size(unit_ff, nf, gaps)
    for m, layer in M.items():
        _rect(c, layer, 0, 0, w, BUS)
        _rect(c, layer, 0, h - BUS, w, h)
        for i in range(nf):
            south = dummy or (i + m) % 2 == 0
            north = dummy or not south
            _rect(c, layer, i * P, 0 if south else BUS + SP, i * P + W, h if north else h - BUS - SP)
    for n in V:
        for i in range(nf):
            for y in (BUS // 2, h - BUS // 2):
                _via(c, n, i * P + W // 2, y)
    _label(c, "d" if dummy else "a", 2, w // 2, BUS // 2)
    if not dummy:
        _label(c, "b", 2, w // 2, h - BUS // 2)
    return c


def _net(name, plate):
    return "dum" if name == "-" else f"{name}_{plate}"


def generate(unit_ff, rows, cols, assignment, dummies=True, name="momcap_array"):
    """Write the array's GDS; returns (gds_path, cell name)."""
    if len(assignment) != rows or any(len(r) != cols for r in assignment):
        raise ValueError(f"assignment is not {rows} x {cols}")
    lib = gdstk.Library()
    top = lib.new_cell(name)
    cells = {False: _unit(lib, unit_ff, NF, False)}
    nets = {p: sorted({_net(n, p) for r in assignment for n in r} | ({"dum"} if dummies else set()))
            for p in "ab"}
    if "dum" in nets["a"]:
        cells[True] = _unit(lib, unit_ff, NF, True)
    if dummies:
        edge = _unit(lib, unit_ff, NF_DUM, True)
    uw, uh = _size(unit_ff)
    dw = _size(unit_ff, NF_DUM)[0]
    x0 = dw + GAP_X if dummies else 0
    width = x0 + cols * (uw + GAP_X) - GAP_X + (dw + GAP_X if dummies else 0)
    chan = {p: SP + len(nets[p]) * TRK for p in "ab"}      # tracks + the gap to the units
    pitch_y = chan["a"] + uh + chan["b"] + SP
    trunk = {("a", n): -(i + 1) * TRK for i, n in enumerate(nets["a"])}
    trunk |= {("b", n): width + (i + 1) * TRK for i, n in enumerate(nets["b"])}
    labelled = set()
    seen = defaultdict(list)                               # trunk -> track y
    for r, row in enumerate(assignment):
        y = r * pitch_y
        place = [(x0 + c * (uw + GAP_X), cells[n == "-"], uw, n) for c, n in enumerate(row)]
        if dummies:
            place += [(0, edge, dw, "-"), (width - dw, edge, dw, "-")]
        track = {}
        for p in "ab":
            for i, n in enumerate(nets[p]):
                track[p, n] = y - SP - TRK * i - BUS // 2 if p == "a" else y + uh + SP + TRK * i + BUS // 2
        used = set()
        for x, cell, w, n in place:
            top.add(gdstk.Reference(cell, (x / 1e3, y / 1e3)))
            xc = x + w // 2
            for p in "ab":
                key = (p, _net(n, p))
                used.add(key)
                yt = track[key]
                lo, hi = (yt - BUS // 2, y + BUS) if p == "a" else (y + uh - BUS, yt + BUS // 2)
                _rect(top, M[2], xc - BUS // 2, lo, xc + BUS // 2, hi)
                _via(top, 2, xc, yt)
        for key in sorted(used):
            yt, xt = track[key], trunk[key]
            xs = [x + w // 2 for x, _, w, n in place if (key[0], _net(n, key[0])) == key] + [xt]
            _rect(top, M[3], min(xs) - BUS // 2, yt - BUS // 2, max(xs) + BUS // 2, yt + BUS // 2)
            _via(top, 2, xt, yt)
            seen[key].append(yt)
    for key, ys in seen.items():
        xt = trunk[key]
        _rect(top, M[2], xt - BUS // 2, min(ys) - BUS // 2, xt + BUS // 2, max(ys) + BUS // 2)
        if key[1] not in labelled:             # dum's two trunks join through the dummies
            _label(top, key[1], 2, xt, min(ys))
            labelled.add(key[1])
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, f"{name}.gds")
    lib.write_gds(path)
    return path, name


def netlist(assignment, name, unit_ff=UNIT_FF, dummies=True):
    """LVS reference: a unit is an empty black-box subcircuit; dummies are just metal on dum."""
    u = f"momcap_u{round(unit_ff * 1000)}_{NF}"
    body = [f"Xu{r}_{c} {n}_a {n}_b {u}" for r, row in enumerate(assignment)
            for c, n in enumerate(row) if n != "-"]
    ports = {_net(n, p) for row in assignment for n in row for p in "ab"} | (
        {"dum"} if dummies else set())
    return "\n".join([f"* {name}: MOM array", f".subckt {u} a b", ".ends",
                      f".subckt {name} {' '.join(sorted(ports))}", *body, ".ends", ""])


def extract(gds, cell):
    """Capacitance between every pair of nets, in fF (scripts/pex_block.sh, C only)."""
    r = subprocess.run([os.path.join(REPO, "scripts", "pex_block.sh"), gds, cell],
                       capture_output=True, text=True, env={**os.environ, "PEX_R": "0"})
    if r.returncode:
        raise RuntimeError(r.stdout + r.stderr)
    scale = {"a": 1e-3, "f": 1.0, "p": 1e3, "n": 1e6}
    caps = defaultdict(float)
    with open(r.stdout.strip()) as f:
        for ln in f:
            m = re.match(r"C\d+ (\S+) (\S+) ([\d.e+-]+)([afpn])", ln)
            if m:
                caps[frozenset(m.group(1, 2))] += float(m[3]) * scale[m[4]]
    return dict(caps)


def _area(gds, cell):
    (x0, y0), (x1, y1) = next(c for c in gdstk.read_gds(gds).cells if c.name == cell).bounding_box()
    return (x1 - x0) * (y1 - y0)


def loop_area_um2():
    """Every signal cap of the loop, both sides: the int1 and int2 arrays and Cdac2."""
    return 2 * (_area(*generate(UNIT_FF, 5, 5, INT1, name="momcap_int1"))
                + _area(*generate(UNIT_FF, 1, 5, INT2, name="momcap_int2"))
                + _area(*generate(CDAC2_FF, 1, 1, [["cdac2"]], name="momcap_cdac2")))


def report(unit_caps, array_caps):
    """Text of analog/results/momcap.txt."""
    w, h = unit_size(UNIT_FF)
    c = unit_caps[frozenset(("c_a", "c_b"))]
    lib = gdstk.read_gds(generate(UNIT_FF, 5, 5, INT1, name="momcap_int1")[0])
    (bx0, by0), (bx1, by1) = next(x for x in lib.cells if x.name == "momcap_int1").bounding_box()
    area = (bx1 - bx0) * (by1 - by0)
    n = Counter(x for r in INT1 for x in r)
    tot = sum(v for k, v in n.items() if k != "-") * UNIT_FF
    L = ["# MOM unit capacitor, Metal1-Metal4 (analog/layout/momcap.py; Magic extraction, not silicon)",
         f"unit: {c:.2f} fF in {w:.2f} x {h:.2f} um = {c / (w * h):.3f} fF/um2 (unit alone, no routing)",
         f"int1 array, one side: {tot:.0f} fF in {bx1 - bx0:.2f} x {by1 - by0:.2f} um = {area:.0f} um2,"
         f" {tot / area:.3f} fF/um2 with routing, dummies and 2 spare units",
         f"all loop caps, both sides, int1 + int2: {loop_area_um2():.0f} um2",
         "", "cap    extracted fF   nominal   error %   a-plate other fF   b-plate other fF"]
    for k in ("cs", "ci", "cdac"):
        a, b = f"{k}_a", f"{k}_b"
        v, nom = array_caps[frozenset((a, b))], n[k] * UNIT_FF
        oth = [sum(x for p, x in array_caps.items() if net in p) - v for net in (a, b)]
        L.append(f"{k:5s} {v:13.2f} {nom:9.0f} {100 * (v / nom - 1):+9.2f} {oth[0]:18.1f} {oth[1]:18.1f}")
    ci = array_caps[frozenset(("ci_a", "ci_b"))]
    for k in ("cs", "cdac"):
        x = ci / array_caps[frozenset((f"{k}_a", f"{k}_b"))]
        L.append(f"ci/{k}: {x:.4f}, {100 * (x / (n['ci'] / n[k]) - 1):+.2f} % from nominal")
    return "\n".join(L) + "\n"


def main():
    one = generate(UNIT_FF, 1, 1, [["c"]], dummies=False, name="momcap_one")
    arr = generate(UNIT_FF, 5, 5, INT1, name="momcap_int1")
    text = report(extract(*one), extract(*arr))
    with open(RESULTS, "w") as f:
        f.write(text)
    sys.stdout.write(text)


if __name__ == "__main__":
    main()
