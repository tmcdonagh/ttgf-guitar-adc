# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""Loop switch banks (Plan 2 Task 12): the 13 transmission gates of one integrator.

    gds, cell = generate(1)      # cell "swbank1": every `tg` of int1 in analog/blocks/modulator.py
    ref = netlist(1)             # the same TGs as one subcircuit

Separate TG cells would spend most of their area on tap rings. In a bank the TGs share
diffusions along four chains; the first three mirror each other about the middle one's centre:
    d_p vrefn | s_p  b_p  vcm  d_p  vrefp  d_n  vcm  b_n  s_n | vrefn d_n |   vin_p  a_p  a_n  vin_n
(A first version with d_p vrefn d_n in one piece put both DAC nodes next to s_n only.)
NMOS row below, PMOS row above, columns aligned, one Metal3 trunk per net through both."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ANALOG = os.path.dirname(HERE)
sys.path[:0] = [p for p in (HERE, os.path.join(ANALOG, "blocks")) if p not in sys.path]
import modulator  # noqa: E402
import switches  # noqa: E402
from lay import IMP_TAP, PITCH, RING, RING_GAP, Block, Layout, snap  # noqa: E402
from momcap import OUT  # noqa: E402

CHAINS = (("Sdn{k}p",), ("Sbs{k}p", "Sbv{k}p", "Sdr{k}p", "Sdp{k}p", "Sdn{k}n", "Sdr{k}n", "Sbv{k}n", "Sbs{k}n"),
          ("Sdp{k}n",), ("Sin{k}p", "Ssh{k}", "Sin{k}n"))
EDGE = RING + RING_GAP + IMP_TAP


def _tgs(k):
    """name -> (a, b, en, enb, cell) of integrator k, from the modulator netlist."""
    names = {n.format(k=k) for c in CHAINS for n in c}
    out = {}
    for ln in modulator.netlist().splitlines():
        t = ln.split()
        if t and t[0][1:] in names and t[-1] in switches.SIZES:
            out[t[0][1:]] = (*t[1:5], t[-1])
    assert set(out) == names
    return out


def ports(k):
    return tuple(sorted({n for t in _tgs(k).values() for n in t[:4]})) + ("vdd", "vss")


def netlist(k):
    cells = [switches.tg_netlist(c) for c in sorted({t[4] for t in _tgs(k).values()})]
    return "\n".join([*cells, f".subckt swbank{k} " + " ".join(ports(k)),
                      *(f"X{n} {' '.join(t[:4])} vdd vss {t[4]}" for n, t in _tgs(k).items()),
                      ".ends", ""])


def generate(k):
    """Write the GDS; returns (path, "swbank<k>")."""
    tg = _tgs(k)
    row, breaks = {"n": [], "p": []}, []
    dev = {"n": {}, "p": {}}
    for chain in CHAINS:
        names = [n.format(k=k) for n in chain]
        # walk the chain from its open end (a single TG: d_p ... on the left, ... d_n right)
        node = (set(tg[names[0]][:2]) - set(tg[names[1]][:2])).pop() if len(names) > 1 else (
            f"d{k}p" if row["n"] == [] else "vrefn")
        for n in names:
            a, b, en, enb, cell = tg[n]
            size = switches.SIZES[cell]
            right = b if a == node else a
            c = len(row["n"])
            for pol, g, w in (("n", en, size["wn"]), ("p", enb, size["wp"])):
                d, s = (right, node) if c % 2 == 0 else (node, right)
                dev[pol][n] = (d, g, s, snap(w * 1e3), snap(size["l"] * 1e3))
                row[pol].append(n)
            node = right
        breaks.append(len(row["n"]) - 1)
    B = {p: Block([row[p]], dev[p], breaks[:-1], dummies=False, risers=True,
                  twins={f"{n}{k}p": f"{n}{k}n" for n in "abds"}) for p in "np"}
    # one trunk order for both rows: by position, each enb next to its en
    order = []
    for n in B["n"].order:
        order.append(n)
        if n + "b" in B["p"].nets:
            order.append(n + "b")
    # grounded shields at both ends of the first chain, so s_n does not sit next to the DAC nodes
    i = order.index(f"s{k}n")
    order[i + 1:i + 1] = ["vss "]
    order.insert(order.index(f"s{k}p"), "vss")
    lay, name = Layout(f"swbank{k}"), f"swbank{k}"
    slot = max(B["n"].w, len(order) * PITCH)
    trunk = Block.trunks(order, snap(slot / 2))
    for b in B.values():                                  # lanes for the real trunk positions
        b.place_tracks({n: x - snap((slot - b.w) / 2) for n, x in trunk.items()})
    y, tap, edges = 0, {n: [] for n in order if n.strip() != "vss"}, []
    for pol, net in (("n", "vss"), ("p", "vdd")):
        b = B[pol]
        for n, ys in b.draw(lay, snap((slot - b.w) / 2), y - b.lo, trunk).items():
            tap[n] += ys
        e, _ = lay.ring(pol, (0, y, slot, y + b.hi - b.lo), None)
        lay.label(net, "m1", slot // 10 * 5, e[1] + IMP_TAP + RING // 2)
        edges += [e[1], e[3]]
        y += b.hi - b.lo + 2 * EDGE + 400
    foot = edges[0] + IMP_TAP + RING // 2                 # middle of the NMOS ring's bottom bar
    for n in ("vss", "vss "):
        lay.stack("m1", "m3", trunk[n], foot)
        lay.vwire("m3", trunk[n], foot, max(edges))
    for n, ys in tap.items():
        ys = ys + [min(edges) if n in tg["Ssh%d" % k][2:4] or n[0] == "p" or n[:3] == "sel" else max(edges)]
        lay.vwire("m3", trunk[n], min(ys), max(ys))
        lay.label(n, "m3", trunk[n], ys[-1])
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, f"{name}.gds")
    lay.write(path)
    return path, name


if __name__ == "__main__":
    print(generate(1), generate(2))
