#!/usr/bin/env python3
# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""Assemble the TT analog top cell: gds/<top>.gds and lef/<top>.lef.

Places the analog macro (analog/layout/analog_top_layout.py, drawn here) and the hardened
digital macro in the TT analog template, routes every signal between them and the tile's pins
with analog/layout/router.py, ties unused outputs to VGND, and extends Metal4 straps of both
macros to full-height power ports. Positions come from the macro LEF and the template DEF, so
a re-hardened macro with moved pins still lines up. Magic only writes the LEF.

The analog and digital supplies stay separate inside the tile: TT's Metal5 grid joins them.
Between the macros a strip of substrate taps with its own VGND port catches part of the noise the
digital macro's cells put into the substrate (guard()).

Usage: .venv/bin/python scripts/assemble_top.py
Env:   MAGIC (default scripts/tooling/bin-precheck/magic),
       PDK_ROOT (default: the ciel gf180mcu version pinned by TT precheck)
"""
import os
import re
import subprocess
import sys

import gdstk

REPO = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, os.path.join(REPO, "analog", "layout"))
import analog_top_layout as A  # noqa: E402
import floorplan as F  # noqa: E402
import router as R  # noqa: E402

TOP = "tt_um_tmcdonagh_guitar_adc"
MACRO = "codec_core"
DEF = os.path.join(REPO, "def/tt_analog_2x2.def")
MACRO_GDS = os.path.join(REPO, f"macro/{MACRO}/out/{MACRO}.gds")
MACRO_LEF = os.path.join(REPO, f"macro/{MACRO}/out/{MACRO}.lef")
PRECHECK_PDK = "e8daeda73ca8f5814dbc0b11d1d05802251a3750"
PDK_ROOT = os.environ.get(
    "PDK_ROOT", os.path.expanduser(f"~/.ciel/ciel/gf180mcu/versions/{PRECHECK_PDK}"))
MAGIC = os.environ.get("MAGIC", os.path.join(REPO, "scripts/tooling/bin-precheck/magic"))

X0, Y0 = 256.48, 14.0                  # um: lower left corner of the digital macro
STRIPE_Y = (5.0, 320.36)               # power ports (TT: within 10 um of both edges)
GUARD = (252.6, 254.6)                 # x of the tap strip's Metal4 port, between the macros
STRAPS_FROM = 365.0                    # digital straps right of this become power ports; the
                                       # signals use the space above the macro left of it

# tile pin -> macro pins on the same net ("a." analog, "d." digital)
NETS = {"clk": ["d.clk"], "rst_n": ["d.rst_n"], "ui_in[0]": ["d.bclk"], "ui_in[1]": ["d.lrclk"],
        "ui_in[2]": ["d.cfg_dbg"], "ui_in[3]": ["d.adc_bit_ext"], "ui_in[4]": ["d.cfg_adc_ext"],
        "ui_in[5]": ["a.sel_ext"], "ui_in[6]": ["a.probe_en"],
        "uo_out[0]": ["d.adc_sd"], "uo_out[1]": ["d.adc_fb_pin"],
        "uo_out[3]": ["d.adc_raw"], "uo_out[4]": ["d.clip"],
        "uo_out[5]": ["d.mod_clk", "a.mod_clk"],
        "ua[0]": ["a.ua0"], "ua[1]": ["a.ua1"], "ua[2]": ["a.ua2"], "ua[3]": ["a.ua3"],
        "adc_bit": ["a.adc_bit", "d.adc_bit_int"], "adc_fb": ["d.adc_fb", "a.adc_fb"]}
GROUNDED = ["uo_out[2]", "uo_out[6]", "uo_out[7]", *(f"uio_out[{i}]" for i in range(8)),
            *(f"uio_oe[{i}]" for i in range(8))]
KIND = {"clk": "noisy", "ui_in[0]": "noisy", "ui_in[1]": "noisy", "uo_out[0]": "noisy",
        "uo_out[1]": "noisy", "uo_out[3]": "noisy", "uo_out[5]": "noisy", "adc_bit": "noisy", "adc_fb": "noisy",
        "ua[0]": "quiet", "ua[1]": "quiet", "ua[2]": "quiet"}


def preflight():
    """Fail early with a fix hint when an input or tool is missing."""
    import shutil
    checks = [
        (os.path.isfile(MACRO_GDS) and os.path.isfile(MACRO_LEF),
         f"macro views missing ({MACRO_GDS}, .lef)", f"run scripts/harden_macro.sh {MACRO}"),
        (os.path.isfile(DEF), f"template DEF missing ({DEF})", "restore def/ from git"),
        (os.path.isdir(os.path.join(PDK_ROOT, "gf180mcuD")), f"PDK not found at {PDK_ROOT}",
         "run scripts/tooling/setup_tools.sh"),
        (os.access(MAGIC, os.X_OK), f"magic wrapper not executable ({MAGIC})", "set MAGIC"),
        (shutil.which("docker") is not None, "docker not on PATH", "install docker"),
    ]
    for ok, what, fix in checks:
        if not ok:
            sys.exit(f"preflight: {what}\npreflight: fix: {fix}")


def lef_pins(path):
    """{pin: [(layer, x1, y1, x2, y2), ...]} from a LEF macro."""
    pins, cur, layer = {}, None, None
    for line in open(path):
        s = line.strip()
        if m := re.match(r"PIN (\S+)", s):
            cur = m[1]
            pins[cur] = []
        elif cur and s.startswith("END " + cur):
            cur = None
        elif cur and (m := re.match(r"LAYER (\S+) ;", s)):
            layer = m[1]
        elif cur and (m := re.match(r"RECT (\S+) (\S+) (\S+) (\S+) ;", s)):
            pins[cur].append((layer, *map(float, m.groups())))
        elif s == "OBS":
            break
    return pins


def def_pins(path):
    """({pin: (direction, (x1, y1, x2, y2))} in um, all Metal4, die size) from the template."""
    txt = open(path).read()
    dbu = int(re.search(r"UNITS DISTANCE MICRONS (\d+)", txt)[1])
    pins = {}
    for m in re.finditer(
        r"- (\S+) \+ NET \S+ \+ DIRECTION (\S+).*?\+ LAYER (\S+) \( (\S+) (\S+) \) \( (\S+) (\S+) \)\s*"
        r"\+ PLACED \( (\S+) (\S+) \)", txt, re.S):
        lx, by, rx, ty, ox, oy = (int(v) / dbu for v in m.groups()[3:])
        assert m[3] == "Metal4", m[1]
        pins[m[1]] = (m[2], (ox + lx, oy + by, ox + rx, oy + ty))
    die = re.search(r"DIEAREA \( 0 0 \) \( (\d+) (\d+) \)", txt)
    return pins, (int(die[1]) / dbu, int(die[2]) / dbu)


def nm(box):
    return tuple(round(v * 1e3) for v in box)


def analog_metal():
    """(shapes, vias) of the finished analog macro, its ports' nets and supplies left out."""
    shapes, vias = [], []
    ports = {p for p in A.PORTS}
    own = {}                                     # port -> its metal inside the macro
    for inst, (_, conn) in A.analog_top.instances().items():
        for pin, m, pts in F.metal(inst):
            net = conn.get(pin)
            (own.setdefault(net, []) if net in ports or net == A.VSS else shapes).append((m, pts))
        vias += F.vias(inst)
    for net, drawn in (*A.supplies().items(), *A.wiring().items()):
        for m, b in drawn:
            if isinstance(m, str):
                vias.append((m, b))
            else:
                (own.setdefault(net, []) if net in ports or net == A.VSS else shapes).append(
                    (m, R._poly(b)))
    return shapes, vias, own


def digital_metal(pins, size):
    """The digital macro as one obstacle, with a margin around the signal pins at its edges."""
    w, h = size
    depth = 1.2
    out = [(m, R._poly(nm((X0 + depth, Y0, X0 + w, Y0 + h - depth)))) for m in (2, 3, 4)]
    cell = next(c for c in gdstk.read_gds(MACRO_GDS).cells if c.name == MACRO)
    metal = {36: 2, 42: 3, 46: 4}
    signal = [(int(s[0][-1]), s[1:]) for k, v in pins.items() for s in v
              if k not in ("VDPWR", "VGND")]
    for p in cell.get_polygons(depth=None):
        if p.layer in metal and p.datatype == 0:
            (x0, y0), (x1, y1) = p.bounding_box()
            m = metal[p.layer]
            if (y1 > h - depth - 0.5 or x0 < depth + 0.5) and not any(
                    m == k and x0 < s[2] and s[0] < x1 and y0 < s[3] and s[1] < y1
                    for k, s in signal):
                out.append((m, [(round((X0 + x) * 1e3), round((Y0 + y) * 1e3))
                                for x, y in p.points]))
    return out


def guard():
    """The tap strip: ([(GDS layer, box in um)], [(metal, box in nm)], [(via, box in nm)])."""
    (a, b), (y0, y1) = GUARD, STRIPE_Y
    mid, y0, y1 = (a + b) / 2, y0 + 0.5, y1 - 0.5
    comp = (mid - 0.6, y0, mid + 0.6, y1)
    drawn = [(22, comp), (31, (comp[0] - 0.2, y0 - 0.2, comp[2] + 0.2, y1 + 0.2)),
             (34, (comp[0] + 0.01, y0 + 0.01, comp[2] - 0.01, y1 - 0.01))]
    for i in range(int((y1 - y0 - 0.4) / 0.5)):
        drawn += [(33, (x - 0.11, y0 + 0.2 + i / 2, x + 0.11, y0 + 0.42 + i / 2))
                  for x in (mid - 0.25, mid + 0.25)]
    metal, vias = [(4, nm((a, STRIPE_Y[0], b, STRIPE_Y[1])))], []
    for i in range(int((y1 - y0) // 9.9)):             # stacks up to Metal4, wires pass between
        y = round((y0 + 3 + 9.9 * i) * 200) / 200
        metal += [(m, nm((mid - 0.52, y - 0.19, mid + 0.52, y + 0.19))) for m in (2, 3)]
        vias += [(v, nm((x - 0.13, y - 0.13, x + 0.13, y + 0.13))) for v in ("v1", "v2", "v3")
                 for x in (mid - 0.33, mid + 0.33)]
    return drawn, metal, vias


def straps(pins, left):
    """The Metal4 straps of the digital macro on one side of STRAPS_FROM, as (net, x0, x1)."""
    return [(net, X0 + s[1], X0 + s[3]) for net in ("VDPWR", "VGND") for s in pins[net]
            if s[0] == "Metal4" and (X0 + s[1] < STRAPS_FROM) == left]


def plan():
    """(nets for the router, obstacles, vias)."""
    d_pins = lef_pins(MACRO_LEF)
    size = re.search(r"SIZE (\S+) BY (\S+) ;", open(MACRO_LEF).read())
    size = float(size[1]), float(size[2])
    t_pins, (die_w, die_h) = def_pins(DEF)
    assert X0 + size[0] <= die_w + 1e-6 and Y0 + size[1] < die_h
    shapes, vias, own = analog_metal()
    shapes += digital_metal(d_pins, size)
    shapes += [(4, R._poly(nm((x0, STRIPE_Y[0], x1, STRIPE_Y[1]))))
               for _, x0, x1 in straps(d_pins, left=False)]
    _, strip, strip_vias = guard()
    shapes += [(m, R._poly(b)) for m, b in strip]
    vias += strip_vias
    nets, seen = {}, set()
    for net, ends in NETS.items():
        pins, metal = [], []
        if net in t_pins:
            pins.append([(4, R._poly(nm(t_pins[net][1])))])
            seen.add(net)
        for end in ends:
            side, pin = end.split(".")
            if side == "a":
                m, x, y = A.PORTS[pin]
                x, y = round(x * 200) * 5, round(y * 200) * 5
                pins.append([(m, R._poly((x - R.H, y - R.H, x + R.H, y + R.H)))])
                metal += own.pop(pin)
            else:
                (layer, *b), = d_pins[pin]
                b = (X0 + b[0], Y0 + b[1], X0 + b[2], Y0 + b[3])
                pins.append([(int(layer[-1]), R._poly(nm(b)))])
        nets[net] = R.Net(pins, KIND.get(net, "plain"), metal)
    nets["VGND"] = R.Net([[(4, R._poly(b)) for m, b in A.supplies()[A.VSS] if m == 4],
                          *([(4, R._poly(nm(t_pins[p][1])))] for p in GROUNDED)],
                         metal=own.pop(A.VSS))
    assert not own, sorted(own)
    used = set(NETS) | set(GROUNDED)
    for p, (_, b) in t_pins.items():
        if p not in used and not p.startswith(("VDPWR", "VGND", "VPWR")):
            shapes.append((4, R._poly(nm(b))))
    return nets, shapes, vias, d_pins, t_pins, (die_w, die_h)


def build():
    """The top cell (gdstk) and what the LEF needs: {pin: (direction, [boxes])}."""
    nets, shapes, vias, d_pins, t_pins, (die_w, die_h) = plan()
    # clocks and data may cross the top of the analog macro, not its blocks
    quiet = [(0, 0, round(F.SIZE[0] * 1e3), 304000, 8.0, 8.0)]
    wires = R.route((0, 0, 400000, round(die_h * 1e3)), shapes, nets, vias, regions=quiet,
                    log=print)
    path, cell = A.generate()
    top = gdstk.Cell(TOP)
    analog = {c.name: c for c in gdstk.read_gds(path).cells}
    digital = {c.name: c for c in gdstk.read_gds(MACRO_GDS).cells}
    top.add(gdstk.Reference(analog[cell], (0, 0)), gdstk.Reference(digital[MACRO], (X0, Y0)))
    for net, drawn in wires.items():
        A._draw(top, drawn)
        A._notches(top, drawn, list(nets[net].metal) + [s for pin in nets[net].pins for s in pin])
    drawn, strip, strip_vias = guard()
    top.add(*(gdstk.rectangle(b[:2], b[2:], layer=k) for k, b in drawn))
    A._draw(top, strip + strip_vias)
    layer, text = A.LAYER[4], dict(layer=A.LAYER[4], texttype=10)
    ports = {}
    for p, (direction, b) in t_pins.items():
        if p.startswith(("VDPWR", "VGND", "VPWR")):
            continue
        top.add(gdstk.rectangle(b[:2], b[2:], layer=layer),
                gdstk.rectangle(b[:2], b[2:], layer=layer, datatype=10),     # the pin's extent
                gdstk.Label(p, ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2), **text))
        ports[p] = (direction, [b])
    stripes = [(A.VSS, A.X0, A.X0 + A.STRIPE), (A.VDD, A.X1 - A.STRIPE, A.X1), (A.VSS, *GUARD),
               *straps(d_pins, left=False)]
    for net, x0, x1 in stripes:
        b = (x0, STRIPE_Y[0], x1, STRIPE_Y[1])
        top.add(gdstk.rectangle(b[:2], b[2:], layer=layer),
                gdstk.rectangle(b[:2], b[2:], layer=layer, datatype=10),
                gdstk.Label(net, ((x0 + x1) / 2, (STRIPE_Y[0] + STRIPE_Y[1]) / 2), **text))
        ports.setdefault(net, ("INOUT", []))[1].append(b)
    top.add(gdstk.rectangle((0, 0), (die_w, die_h), layer=0))
    return top, ports


def main():
    preflight()
    top, ports = build()
    for d in ("gds", "lef", "mag"):
        os.makedirs(os.path.join(REPO, d), exist_ok=True)
    gds, lef = (os.path.join(REPO, d, f"{TOP}.{d}") for d in ("gds", "lef"))
    import datetime
    F.library(top).write_gds(gds, timestamp=datetime.datetime(2026, 1, 1))     # reproducible
    use = {"VDPWR": "power", "VGND": "ground"}
    side = {"INPUT": "input", "OUTPUT": "output"}
    tcl = "\n".join("box " + " ".join(f"{v}um" for v in b)
                    + f"\nport class {side.get(d, 'bidirectional')}\nport use {use.get(p, 'signal')}"
                    for p, (d, boxes) in ports.items() for b in boxes)
    tcl_path = os.path.join(REPO, "mag", "assemble_top.tcl")
    with open(tcl_path, "w") as f:
        f.write(f"""# generated by scripts/assemble_top.py - do not edit
drc off
crashbackups stop
gds read {gds}
load {TOP}
port makeall
{tcl}
lef write {lef} -hide -pinonly
quit -noprompt
""")
    rc = subprocess.run(
        [MAGIC, "-dnull", "-noconsole", "-rcfile",
         f"{PDK_ROOT}/gf180mcuD/libs.tech/magic/gf180mcuD.magicrc", tcl_path],
        cwd=REPO, env=dict(os.environ, PDK_ROOT=PDK_ROOT, PDK="gf180mcuD"),
        stdout=open(os.path.join(REPO, "mag", "assemble_top.log"), "w"),
        stderr=subprocess.STDOUT).returncode
    if rc or not os.path.isfile(lef):
        sys.exit(f"magic failed rc={rc}, see mag/assemble_top.log")
    print(f"wrote gds/{TOP}.gds lef/{TOP}.lef")


if __name__ == "__main__":
    main()
