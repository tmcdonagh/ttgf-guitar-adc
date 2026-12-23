# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""Layout of refs (Plan 2 Task 12): reference ladder, VCM divider, pad resistors, MOS decaps.

Bottom to top: the VCM cap bank, the VREFP-VREFN cap bank (they share one substrate ring
side), then the resistors: the 22-unit ladder and the two pad resistors as vertical strips,
the VCM divider as eight horizontal strips on their right. Each net is one Metal3 trunk from
the resistors down into the cap banks and up to a pin on the top edge."""
import os

import refs
import resistor
from decap_layout import array
from lay import IMP_TAP, RING, RING_GAP, VIA, WIRE, Layout, snap
from momcap import OUT

P = refs.DEFAULTS
ROWS = refs.CAP_ROWS


def nm(um):
    return snap(um * 1e3)


def generate():
    """Write the GDS; returns (path, "refs")."""
    assert P["m_diff"] % ROWS == 0 and P["m_vcm"] == P["m_diff"]
    lay = Layout(refs.NAME)
    cv = array("vcm", "vss", ROWS, P["m_vcm"] // ROWS)
    cd = array("vrefp", "vrefn", ROWS, P["m_diff"] // ROWS)
    up = cd.hi - cd.lo + 2 * RING_GAP + RING           # the rings overlap exactly
    e0, _ = lay.ring("n", (0, cv.lo, cv.w, cv.hi), None)
    e1, _ = lay.ring("n", (0, cd.lo + up, cd.w, cd.hi + up), None)

    # resistors, clear of the ring's implant
    poly, gap = "ppolyf_u_1k", 1200
    n, y0 = sum(refs.TAPS), e1[3] + 1900
    lw, ll = nm(P["r_w"]), nm(P["r_l"])
    lad = resistor.string(lay, poly, 0, y0, n, lw, ll)
    x = resistor.size(poly, n, lw, ll)[0] + gap
    pads = resistor.string(lay, poly, x, y0, 2, nm(P["rpad_w"]), nm(P["rpad_l"]))
    x += resistor.size(poly, 2, nm(P["rpad_w"]), 0)[0] + gap + 600
    div = resistor.string(lay, poly, x, y0 - 1300, 2 * P["vd_n"], nm(P["vd_w"]), nm(P["vd_l"]),
                          horizontal=True)
    top = max(div[-1][1], y0) + 1200

    # pads = [dm, vcm_pad, vcm]: strips are joined at their far (top) end
    a = refs.TAPS
    dm, ydm = pads[0][0], div[P["vd_n"]][1]
    trunk = {"vdd": lad[0], "vrefp": lad[a[0]], "vrefn": lad[a[0] + a[1] + a[2]],
             "vss": lad[n], "vcm_pad": pads[1], "vcm": pads[2]}
    ys = {k: [y, top] for k, (_, y) in trunk.items()}
    for k, (tx, y) in trunk.items():
        lay.stack("m1", "m3", tx, y)
    # the two dividers share vdd and vss; the mid point feeds the pad resistor
    for net, (dx, dy) in (("vdd", div[0]), ("vss", div[-1])):
        tx = trunk[net][0]
        lay.hwire("m2", tx, dx, dy)
        lay.square("m1", dx, dy, WIRE)
        lay.square("v1", dx, dy, VIA)
        lay.square("v2", tx, dy, VIA)
        ys[net].append(dy)
    lay.stack("m1", "m3", dm, pads[0][1])
    lay.vwire("m3", dm, pads[0][1], ydm)
    lay.square("v2", dm, ydm, VIA)
    lay.hwire("m2", dm, div[P["vd_n"]][0], ydm)
    lay.square("v1", div[P["vd_n"]][0], ydm, VIA)

    for b, dy in ((cd, up), (cv, 0)):
        for net, t in b.draw(lay, 0, dy, {k: v[0] for k, v in trunk.items()}).items():
            ys[net] += t
    for dy in (e0[1] + IMP_TAP + RING // 2, e1[1] + IMP_TAP + RING // 2,
               e1[3] - IMP_TAP - RING // 2):
        lay.stack("m1", "m3", trunk["vss"][0], dy)
        ys["vss"].append(dy)
    for k, y in ys.items():
        lay.vwire("m3", trunk[k][0], min(y), max(y))
        lay.label(k, "m3", trunk[k][0], top)
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, f"{refs.NAME}.gds")
    lay.write(path)
    return path, refs.NAME


if __name__ == "__main__":
    print(generate())
