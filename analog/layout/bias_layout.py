# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""Layout of bias (Plan 2 Task 12): beta multiplier, startup and the NMOS output mirrors.

One lay.band() row: NMOS (core, startup, 51 mirror units in four rows), the poly resistor,
then the Nwell with the PMOS mirror and the p+ resistor. The 50 um long startup pull-up lies
in its own Nwell along the top. The 1 : 4 core is N2 N2 N1 N2 N2; the mirror rows spread every
output over the array."""
import os

import bias
from lay import IMP_TAP, PITCH, RING, RING_GAP, Block, Layout, band, snap
from momcap import OUT
from resistor import Strip

P = bias.DEFAULTS
EDGE = RING + RING_GAP + IMP_TAP
O1, O2, OI, OP = ("XO_" + o[0] for o in bias.OUTPUTS)


def _pairs(*names, last):
    return [n for name in names for n in (name, name)] + [last]


MIRROR = [_pairs(OP, O1, OI, OP, OP, OI, last=O1),
          _pairs(OI, OP, OP, O2, OP, OP, last="XN3"),
          _pairs(OP, OP, O1, OP, OP, OI, last=None),
          _pairs(OI, OP, OP, O1, OP, OP, last=O1)]
BUSES = ("vss", "ibn_ota1", "ibn_ota2", "ibn_inbuf", "ibn_probebuf", "nb", "sr", "rm", "n1",
         "pg", "su", "vdd")


def _devices():
    dev = {}
    for ln in bias.netlist().splitlines():
        t = ln.split()
        if "fet_" in ln:
            f = dict(x.split("=") for x in t if "=" in x)
            dev[t[0]] = (t[1], t[2], t[3], *(snap(float(f[k][:-1]) * 1e3) for k in "wl"))
            m = {n: sum(r.count(n) for r in MIRROR) for n in dev if n.startswith("XO_")}
            assert t[0] not in m or m[t[0]] == int(f["m"]), t[0]
    return dev


# (block, net): Metal3 wires side by side, where one via would carry too much (em.py)
WIDE = {("mirror", "vss"): 4, ("mirror", "ibn_probebuf"): 2}


def _blocks():
    dev = _devices()
    return {
        "mirror": Block(MIRROR, dev, [11], {"nb": "b"}),   # cut beside the unused 52nd place
        "core": Block([["XN2", "XN2", "XN1", "XN2", "XN2"]], dev, [1, 2], {"n1": "b"}),
        "sense": Block([["XS2"]], dev, dummies=False),
        "inject": Block([["XS3"]], dev, dummies=False),
        "r": Strip("ppolyf_u_1k", ("rm", "sr"), snap(P["r_w"] * 1e3), snap(P["r_l"] * 1e3)),
        "pmos": Block([["XP1~", "XP2~", "XP3"]], dev, [1], {"pg": "b"}),
        "rp": Strip("pplus_u", ("rm", "vss"), snap(P["rp_w"] * 1e3), snap(P["rp_l"] * 1e3)),
    }


def generate():
    """Write the GDS; returns (path, "bias")."""
    dev, blocks = _devices(), _blocks()
    lay = Layout(bias.NAME)
    bus, ring, span = band(
        lay, [("vss", "n", ["mirror", "core", "sense", "inject"], 2200),
              ("res", None, ["r"], 2200), ("vdd", "p", ["rp", "pmos"], 0)],
        blocks, BUSES, {o[0]: ("mirror", "bottom") for o in bias.OUTPUTS}, ("vss", "vdd"),
        WIDE)

    # startup pull-up above the row; its trunks come down in the gaps around the resistor
    s1 = Block([["XS1"]], dev, dummies=False)
    gap = ring["vss"][2]
    y0 = ring["vdd"][3] + 1400 + EDGE - s1.lo
    x0 = ring["vdd"][2] - EDGE - s1.w
    r1, _ = lay.ring("p", (x0, y0 + s1.lo, x0 + s1.w, y0 + s1.hi), None)
    trunk = {"su": gap + 400, "vss": gap + 400 + PITCH, "vdd": ring["vdd"][0] - 400}
    taps = s1.draw(lay, x0, y0, trunk)
    ry = r1[1] + IMP_TAP + RING // 2
    lay.stack("m1", "m3", trunk["vdd"], ry)
    taps["vdd"].append(ry)
    for net, x in trunk.items():
        lay.vwire("m3", x, bus[net], max(taps[net]))
        lay.stack("m3", "m4", x, bus[net])
        lay.hwire("m4", min(x, span[net][0]), max(x, span[net][1]), bus[net])
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, f"{bias.NAME}.gds")
    lay.write(path)
    return path, bias.NAME


if __name__ == "__main__":
    print(generate())
