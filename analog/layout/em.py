# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""DC current through the vias and wires of the amplifiers and buffers (electromigration).

    .venv/bin/python analog/layout/em.py        # writes analog/results/em.txt

lay.band() joins every net of a block by one Metal3 trunk: a Via2 per transistor row, then Via3 to
the net's Metal4 bus. All the block's current in that net passes the Via3. The operating point
gives each device's current, the placement says which row and trunk carries it. No DRC deck looks
at this. The limits are the maximum DC densities of the PDK's tech LEF."""
import collections
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ANALOG = os.path.dirname(HERE)
sys.path[:0] = [HERE, ANALOG, os.path.join(ANALOG, "blocks"), os.path.join(ANALOG, "sim")]
import bias  # noqa: E402
import bias_layout  # noqa: E402
import buf_layout  # noqa: E402
import inbuf  # noqa: E402
import lay  # noqa: E402
import ota  # noqa: E402
import ota_layout  # noqa: E402
import probebuf  # noqa: E402
import spice  # noqa: E402

VIA_UA = 180.0                         # per 0.26 um via
WIRE_UA = 0.67e3 * lay.WIRE / 1e3      # per minimum wire (0.67 mA/um)
CASES = (("typical", 27, None), ("typical", 125, None), ("typical", 125, "res_ff"))
ROOM, HOT = CASES[:2]                  # the limits are for years of use: 125 C all the time is
                                       # already pessimistic, so res_ff on top is only reported
# On only while someone measures with ui[6] = 1 (docs/info.md); one via each, 309 uA at 27 C.
PROBE = {("probebuf", "sb", "pb"), ("probebuf", "sb", "ibias")}
OUTS = ("ibn_ota1", "ibn_ota2", "ibn_inbuf", "ibn_probebuf")


def _op(cell, txt, bench, case, vdd=3.3):
    """{device: (d, s, |I| in uA, multiplicity)} at the operating point of `X1 ... cell`."""
    i = txt.index(f".subckt {cell} ")
    body = txt[i:txt.index(".ends", i)]
    dev, new = {}, []
    for ln in body.splitlines():
        t = ln.split()
        if ln.startswith("X") and "fet_" in ln:
            m = re.search(r"\bm=(\d+)", ln)
            dev[t[0]] = (t[1], t[3], int(m[1]) if m else 1)
            new += [" ".join([t[0], f"dd_{t[0]}", *t[2:]]), f"Vd_{t[0]} {t[1]} dd_{t[0]} 0"]
        else:
            new.append(ln)
    corner, temp, res = case
    d = spice.run(txt.replace(body, "\n".join(new) + "\n") + bench + "\n.op\n.save "
                  + " ".join(f"i(v.x1.vd_{k})" for k in dev) + "\n",
                  corner=corner, temp=temp, vdd=vdd, res_corner=res)
    return {k: (a, s, abs(float(d[f"i(v.x1.vd_{k.lower()})"][0])) * 1e6, m)
            for k, (a, s, m) in dev.items()}


def _tally(blocks, cur):
    """Trunk current {(block, net): uA} and that of its busiest row."""
    trunk, busy = collections.Counter(), collections.Counter()
    for b, rows in blocks.items():
        for row in rows:
            here = collections.Counter()
            for u in filter(None, row):
                d, s, i, m = cur[u.rstrip("~")]
                for net in (d, s):
                    here[net] += i / m
            for net, v in here.items():
                trunk[b, net] += v
                busy[b, net] = max(busy[b, net], v)
    return trunk, busy


def _bias(out):
    return "\n".join(["", bias.netlist(), "Vdd vdd 0 {vdd}", "Vcm vcm 0 {vdd/2}",
                      "Xbi vdd 0 " + " ".join("ib" if x == out else f"bo_{x}" for x in OUTS) + " bias",
                      *(f"Vb_{x} bo_{x} 0 0.6" for x in OUTS if x != out), ""])


def _ota(scale, case):
    """Mean of the two chopper states: electromigration follows the average current."""
    chop = scale == 1.0
    fb = ("Rf1 outn inp 1e6\nRf2 outp inn 1e6\n"
          "Bc ctl 0 v=v(ib)+0.5*(v(outp)+v(outn))-v(vcm)\n")
    out = "ibn_ota1" if chop else "ibn_ota2"
    runs = [_op("ota_fc", ota.netlist(scale, chop), _bias(out) + fb + "X1 vdd 0 inp inn outp outn ctl ib "
                + f"{pins}ota_fc\n", case)
            for pins in (("vdd 0 0 vdd ", "0 vdd vdd 0 ") if chop else ("",))]
    return {k: (*v[:2], sum(r[k][2] for r in runs) / len(runs), v[3]) for k, v in runs[0].items()}


def _buffer(name, case):
    mod = {"inbuf": inbuf, "probebuf": probebuf}[name]
    pins = {"vdd": "vdd", "vss": "0", "in": "in", "out": "out", "en": "vdd", "ibias": "ib",
            "vcm": "vcm", "gain_sel": "0"}
    return _op(name, buf_layout.CELLS[name]["source"](), _bias(f"ibn_{name}")
               + "Vin in 0 {vdd/2}\nCl out 0 1p\nX1 " + " ".join(pins[p] for p in mod.PORTS)
               + f" {name}\n", case)


def _currents(case):
    """The bias block with all four outputs on (the probe buffer's too)."""
    return _op("bias", bias.netlist(), "\nVdd vdd 0 {vdd}\n" + "".join(
        f"Vb_{x} bo_{x} 0 {{vdd-1}}\n" for x in OUTS) + "X1 vdd 0 "
        + " ".join(f"bo_{x}" for x in OUTS) + " bias\n", case)


def cells():
    """{cell: (placement, function case -> device currents, {(block, net): wires side by side})}."""
    out = {f"ota{n}": ({k: b.rows for k, b in ota_layout._blocks(s, s == 1.0).items()},
                       lambda case, s=s: _ota(s, case), ota_layout.WIDE.get(s, {}))
           for n, s in ((1, 1.0), (2, 0.25))}
    for n in ("inbuf", "probebuf"):
        c = buf_layout.CELLS[n]
        out[n] = ({k: b[0] for k, b in c["blocks"].items()},
                  lambda case, n=n: _buffer(n, case), c.get("wide", {}))
    out["bias"] = ({k: b.rows for k, b in bias_layout._blocks().items() if hasattr(b, "rows")},
                   _currents, bias_layout.WIDE)
    return out


def loads(case):
    """[(cell, block, net, trunk uA, busiest row uA, wires side by side)]."""
    out = []
    for name, (blocks, run, wide) in cells().items():
        trunk, busy = _tally(blocks, run(case))
        out += [(name, *k, trunk[k], busy[k], wide.get(k, 1)) for k in trunk]
    return out


def report():
    rows = [loads(c) for c in CASES]
    L = ["# DC current per Metal3 trunk (analog/layout/em.py), from the simulated operating point.",
         f"# Limits of the PDK's tech LEF: {VIA_UA:.0f} uA per via, {WIRE_UA:.0f} uA per minimum wire.",
         "# n = wires (and vias) side by side; load = share of the via limit at 125 C (probebuf: 27 C).",
         "cell      block  net     27 C  125 C  125 C, res_ff [uA]   n  load"]
    for a, b, c in sorted(zip(*rows), key=lambda r: -r[2][3]):
        if c[3] > 100:
            L.append(f"{c[0]:9s} {c[1]:6s} {c[2]:6s} {a[3]:5.0f} {b[3]:6.0f} {c[3]:14.0f} {c[5]:9d} "
                     f"{(a if c[0] == 'probebuf' else b)[3] / c[5] / VIA_UA:5.0%}")
    text = "\n".join(L) + "\n"
    with open(os.path.join(ANALOG, "results", "em.txt"), "w") as f:
        f.write(text)
    print(text)


if __name__ == "__main__":
    report()
