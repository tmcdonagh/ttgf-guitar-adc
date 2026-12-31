# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""Layout of inbuf, inmux and probebuf (Plan 2 Task 13).

    gds, cell = generate("inbuf")      # or "inmux", "probebuf"
    ref = netlist("inbuf")             # LVS reference: Cc as a MOM cell, wide devices in fingers

Each is one lay.band() row. The native input pair sits in its own ring (NAT overlaps its COMP by
2 um), as does the snubber's native-NMOS capacitor (NAT.6: one potential per NAT), inbuf's PMOS pair in its own Nwell on its source net `tp`. Cc is one tall MOM unit at the
right end. inbuf's `out` is sensed through its own wire (SENSE): both input pairs' feedback gates
join `out` only at the output PMOS, where the pin is. With one wire for both, the output stage's
100 uA put ~1 mV between the two pairs' gates: an offset between the pairs, and 15 dB of THD at
ss 125 C. probebuf's input TG halves are neighbours, which keeps the `in` wire short.

Pads: inbuf `in` goes to ua[0] through esdin (esd.py), inmux `ext` to ua[1], probebuf `out` to
ua[3]. The first ESD stage is in the Tiny Tapeout pads. `in` reaches only gates: esdin's diodes also
drain what the etching plasma leaves on its wire. `ext` and `out` end on source / drain diffusion,
which protects them."""
import os
import sys

import gdstk

HERE = os.path.dirname(os.path.abspath(__file__))
ANALOG = os.path.dirname(HERE)
sys.path[:0] = [p for p in (HERE, os.path.join(ANALOG, "blocks")) if p not in sys.path]
import inbuf  # noqa: E402
import momcap  # noqa: E402
import probebuf  # noqa: E402
from lay import PITCH, SP, VIA, WIRE, Block, Layout, band, snap  # noqa: E402
from resistor import Strip  # noqa: E402

NW_SPACE, RING_SPACE = 1400, 400


SENSE = "out#"                         # layout-only name of the current-free part of `out`


def _rows(text):
    """ "A B~ - / C D E" -> rows of device names (X prefix added), bottom row first."""
    return [[None if t == "-" else "X" + t for t in r.split()] for r in text.split("/")]


def _b(rows, cut=(), **bars):
    return _rows(rows), list(cut), {n: side for side, n in bars.items()} or None


CELLS = {
    "inbuf": dict(
        sense=("nat", "pp"), join="pu",
        source=lambda: inbuf.netlist(nf_pc=4, nf_vc=2).split(".subckt inmux")[0],
        ports=inbuf.PORTS, cap_nf=58,
        # Metal3 wires side by side, where one via would carry too much (em.py)
        wide={("pu", "vdd"): 3, ("pu", "out"): 2, ("pu", "pb"): 2},
        blocks={
            "nvb": _b("NT NT / NT NT / NB NL3 / NL5 -", [0]),
            "nf": _b("NF1 NF2 / NF2 NF1 / NF1 NF2 / NF2 NF1 / NF1 NF2", [0]),
            "nc": _b("NC1 NC2~", [0]),
            "no": _b("NO"), "nvc": _b("NVC"), "ien": _b("IEN"),
            "noff": _b("SX~ SN~"),
            "nat": _b("N1~ N2~ N2~ N1~", b="out", t="in"),
            "nvs": _b("NVS"),
            "csn": _b("CSN CSN"),
            "pp": _b("P1~ P2~ P2~ P1~", b="out", t="in"),
            "ps": _b("PS PS PS PS"),
            "pf": _b("PF1 PF1 PF2 PF2 PF2 PF2 PF1 PF1 PF1 PF2 PDF", [8]),
            "pc": _b("PC1 PC1 PC1 PC1 PC2 PC2 PC2 PC2", [3]),
            "pvc": _b("PVC PVC"),
            "pu": _b("PD PD PO PO PD PD PO PO PL1 - / PO PO PD PD PO PO PD PD PL2 - / "
                     "PD PD PO PO PD PD PO PO PL4 - / PO PO PD PD PO PO PD PD PT PT / "
                     "PD PD PO PO PD PD PO PO - -", [8]),
            "sb": _b("SB"), "poff": _b("IEP~ SU~ SF", [1]),
        },
        strips={"rn1": ("sn1", "vss", "r_nf"), "rn2": ("sn2", "vss", "r_nf"),
                "rv": ("rv", "vdd", "r_vcp"), "rsn": ("csn", "out", "r_sn"),
                "rvs": ("svs", "vss", "r_vs")},
        regions=[("vss", "n", ["nvb", "nf", "nc", "no", "nvc", "ien", "noff"], 1100),
                 ("res", None, ["rn1", "rn2", "rv", "rsn", "rvs"], 1100),
                 ("vss", "nat", ["csn"], RING_SPACE),
                 ("vss", "nat", ["nvs"], RING_SPACE),
                 ("vss", "nat", ["nat"], NW_SPACE), ("tp", "p", ["pp", "ps"], NW_SPACE),
                 ("vdd", "p", ["pvc", "pc", "pf", "pu", "sb", "poff"], 0)],
        pins={"in": ("nat", "bottom"), "out": ("pu", "bottom"), "en": ("ien", "bottom"),
              "ibias": ("sb", "bottom")}),
    "probebuf": dict(
        order={"tn": ["g", "en", "in"], "tp": ["in", "enb", "g"]},
        source=lambda: probebuf.netlist(nf_po=5), ports=probebuf.PORTS, cap_nf=50,
        wide={("pu", "vdd"): 4, ("pu", "pb"): 4},
        blocks={
            "nvb": _b("NO NO / NO NL3 / NB NS1 / NS2 -", [0]), "nt": _b("NT"),
            "nc": _b("NC1 NC2~", [0]), "nvc": _b("NVC"), "ien": _b("IEN"), "noff": _b("SN"),
            "tn": _b("TN"), "gd": _b("GD"),
            "nat": _b("N1~ N2~", b="out", t="g"),
            "pu": _b("PD PD PD PD PD PD PD PD PL1 / PD PD PD PD PD PD PD PD PL2 / "
                     "PD PD PD PD PD PD PD PD - / PD PD PD PD PD PD - - -", [7]),
            "pf": _b("PF1 PF2", [0]), "pc": _b("PC1 PC2~", [0]), "pvc": _b("PVC"),
            "po": _b("PO PO PO PO PO"), "sb": _b("SB"), "tp": _b("TP"),
            "poff": _b("IEP~ SU~ SX1 SX2~", [1, 2]),
        },
        strips={},
        regions=[("vss", "n", ["nvb", "nt", "nc", "nvc", "ien", "noff"], RING_SPACE),
                 ("vss", "nat", ["nat"], RING_SPACE), ("vss", "n", ["gd", "tn"], NW_SPACE),
                 ("vdd", "p", ["tp", "pf", "pc", "pvc", "pu", "po", "sb", "poff"], 0)],
        pins={"in": ("tn", "bottom"), "out": ("po", "bottom"), "en": ("ien", "bottom"),
              "ibias": ("sb", "bottom")}),
    "inmux": dict(
        source=inbuf.mux_netlist, ports=inbuf.MUX_PORTS, cap_nf=0,
        blocks={"in": _b("IN"), "n": _b("BN EN", b="selb", t="sel"),
                "ip": _b("IP"), "p": _b("BP EP", b="sel", t="selb")},
        strips={},
        regions=[("vss", "n", ["in", "n"], RING_SPACE), ("vdd", "p", ["p", "ip"], 0)],
        pins={"buf": ("n", "bottom"), "ext": ("n", "bottom"), "sel": ("in", "bottom"),
              "out": ("p", "top")}),
}


def _parse(name):
    """Devices (d, g, s, w, l in nm), resistors (w, l) by name, and the cap (a, b, fF)."""
    dev, res, cap = {}, {}, None
    for ln in CELLS[name]["source"]().splitlines():
        t = ln.split()
        f = dict(x.split("=") for x in t if "=" in x)
        if "fet_" in ln:
            dev[t[0]] = (t[1], t[2], t[3], *(snap(float(f[k][:-1]) * 1e3) for k in "wl"))
        elif "ppolyf" in ln:
            res[t[0]] = tuple(snap(float(f[k][:-1]) * 1e3) for k in ("r_width", "r_length"))
        elif ln.startswith("CC "):
            cap = (t[1], t[2], float(t[3][:-1]))
    return dev, res, cap


def netlist(name):
    c = CELLS[name]
    txt, cap = c["source"](), _parse(name)[2]
    if cap:
        u = f"momcap_u{round(cap[2] * 1000)}_{c['cap_nf']}"
        txt = "\n".join(f"XCC {cap[0]} {cap[1]} {u}" if ln.startswith("CC ") else ln
                        for ln in txt.splitlines())
        txt = f".subckt {u} a b\n.ends\n{txt}\n"
    return txt


def _counts(name):
    """The placement holds every device with its multiplicity."""
    c, have = CELLS[name], {}
    for rows, _, _ in c["blocks"].values():
        for u in (u.rstrip("~") for r in rows for u in r if u):
            have[u] = have.get(u, 0) + 1
    want = {ln.split()[0]: int(ln.split(" m=")[1].split()[0])
            for ln in c["source"]().splitlines() if "fet_" in ln}
    assert have == want, {k: (have.get(k), want.get(k)) for k in have.keys() | want.keys()
                          if have.get(k) != want.get(k)}


def generate(name):
    """Write the GDS; returns (path, name)."""
    c = CELLS[name]
    _counts(name)
    dev, res, cap = _parse(name)
    blocks = {}
    for k, (rows, cut, bars) in c["blocks"].items():
        d = dev
        if k in c.get("sense", ()):
            d = {n: tuple(SENSE if t == "out" else t for t in v) for n, v in dev.items()}
            bars = {SENSE if n == "out" else n: side for n, side in bars.items()}
        blocks[k] = Block(rows, d, cut, bars, dummies=False, native=k in ("nat", "csn", "nvs"))
    for k, order in c.get("order", {}).items():
        assert sorted(order) == blocks[k].nets
        blocks[k].nets = order
    size = {"r_nf": res.get("XRN1"), "r_vcp": res.get("XRV"),
            "r_sn": res.get("XRSN"), "r_vs": res.get("XRVS")}
    for k, (a, b, r) in c["strips"].items():
        blocks[k] = Strip("ppolyf_u_1k", (a, b), *size[r])
        blocks[k].pad = max(0, blocks[k].w - 1000) // 2    # band() leaves room for 1 um strips
    inner = sorted({n for b in blocks.values() for n in b.nets} - {"vss", "vdd"})
    lay = Layout(name)
    bus, ring, span = band(lay, c["regions"], blocks, ("vss", *inner, "vdd"), c["pins"],
                           ("vss", "vdd"), c.get("wide", {}))
    if "join" in c:
        x, lo, hi = lay.trunks[c["join"], "out"]
        y = bus[SENSE]
        lay.vwire("m3", x, min(lo, y), max(hi, y))
        lay.square("v3", x, y, VIA)
        lay.hwire("m4", span[SENSE][1], x, y)
    right = max(r[2] for r in ring.values())
    if cap:
        a, b, ff = cap
        nf = c["cap_nf"]
        unit = momcap._unit(lay.lib, ff, nf, False, nf - 1)
        (ux0, _), (ux1, uh) = unit.bounding_box()
        uh = snap(uh * 1e3)
        x0 = right + 2 * PITCH + SP + WIRE
        y0 = snap((min(r[1] for r in ring.values()) + max(r[3] for r in ring.values()) - uh) / 2)
        lay.cell.add(gdstk.Reference(unit, (x0 / 1e3, y0 / 1e3)))
        for i, (net, y) in enumerate(((a, y0 + momcap.BUS // 2), (b, y0 + uh - momcap.BUS // 2))):
            x = right + SP + WIRE // 2 + i * PITCH
            lay.hwire("m4", span[net][1], x, bus[net])
            lay.square("v3", x, bus[net], VIA)
            lay.vwire("m3", x, bus[net], y)
            lay.hwire("m3", x, x0 + WIRE, y)
    for i, port in enumerate(p for p in c["ports"] if p not in {*inner, "vss", "vdd"}):
        x = ring["vdd"][0] - 700 - i * PITCH            # a port nothing connects to (docstring)
        y = max(r[3] for r in ring.values())
        lay.vwire("m3", x, y - 1000, y)
        lay.label(port, "m3", x, y)
    os.makedirs(momcap.OUT, exist_ok=True)
    path = os.path.join(momcap.OUT, f"{name}.gds")
    lay.write(path)
    return path, name


if __name__ == "__main__":
    for n in CELLS:
        print(generate(n))
