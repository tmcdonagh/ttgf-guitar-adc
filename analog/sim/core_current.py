# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""The hardened core's supply current over one mod_clk period -> core_current.csv.

    .venv/bin/python analog/sim/core_current.py        # after every harden; ~20 min, ~3 GB

1. Icarus runs the macro's netlist with the SDF delays of the last harden for 27 audio frames, on
   a sigma-delta modulated sine, and checks its outputs against the RTL on every clk. Normal use:
   cfg_dbg = 0, so adc_fb_pin and adc_raw stay 0.
2. The state of every net becomes the start of an ngspice run of the whole core: every standard cell
   extracted by Magic (stdcell_pex.py), every net's capacitance from the SPEF, ideal supply,
   typical 27 C 3.3 V.
3. The current from 0.43 ns before the clk edge that samples the comparator (the one the clock
   gate skips) to 4 clk later is thinned out to about 400 points."""
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [HERE, os.path.join(REPO, "analog", "blocks")]
import clockgen  # noqa: E402
import spice  # noqa: E402
import stdcell_pex  # noqa: E402

WORK = os.path.join(REPO, "build", "core_current")
FINAL = os.path.join(REPO, "macro", "codec_core", "runs", "harden", "final")
NETLIST = os.path.join(REPO, "macro", "codec_core", "out", "codec_core.pnl.v")
CSV = os.path.join(HERE, "core_current.csv")
P = clockgen.PREFIX
T = 40.69e-9
NO_CURRENT = ("antenna", "endcap", "filltie", "fill_1", "fill_2", "fill_4", "fill_8")
FLOPS = ("dffq", "dffrnq", "dffsnq", "dffnrnq")
INPUTS = ("clk", "bclk", "lrclk", "adc_bit_int")
START = 14000                          # clk edge where the recording starts
QUIET = ("VDPWR", "VGND", "1'b0", "1'b1")

BENCH = """`timescale 1ns/1ps
module tb;
  reg clk=0, rst_n=0; always #20.345 clk=~clk;
  reg [2:0] bdiv=0; reg [5:0] bcnt=0; reg bclk=0, lrclk=0;
  integer n=0; reg sdb=0; wire vdd=1, vss=0;
  wire sd,fb,fbp,raw,mck,clip, sdr,fbr,fbpr,rawr,mckr,clipr;
  codec_core dut(.adc_bit_ext(1'b0),.adc_bit_int(sdb),.adc_fb(fb),.adc_fb_pin(fbp),.adc_raw(raw),.adc_sd(sd),
    .bclk(bclk),.cfg_adc_ext(1'b0),.cfg_dbg(1'b0),.clip(clip),.clk(clk),.lrclk(lrclk),.mod_clk(mck),.rst_n(rst_n),
    .VDPWR(vdd),.VGND(vss));
  codec_rtl gold(.adc_bit_ext(1'b0),.adc_bit_int(sdb),.adc_fb(fbr),.adc_fb_pin(fbpr),.adc_raw(rawr),.adc_sd(sdr),
    .bclk(bclk),.cfg_adc_ext(1'b0),.cfg_dbg(1'b0),.clip(clipr),.clk(clk),.lrclk(lrclk),.mod_clk(mckr),.rst_n(rst_n));
  // I2S clocks: clk/8 and clk/512, 3 ns after a falling clk edge
  always @(negedge clk) begin
    bdiv<=bdiv+1;
    if (bdiv[1:0]==3) begin
      bclk<= #3 ~bclk;
      if (bclk) begin bcnt<=bcnt+1; if (bcnt[4:0]==31) lrclk<= #3 ~lrclk; end
    end
  end
  // second-order sigma-delta of a sine: realistic decimator activity
  real x1=0,x2=0,in; integer k=0;
  always @(posedge mckr) begin
    k=k+1; in=0.5*$sin(6.2831853*k/6144.0)+0.02;
    x1=x1+0.25*(in-(fbr?1.0:-1.0)); x2=x2+0.25*x1-0.125*(fbr?1.0:-1.0); sdb <= #5 (x2>=0);
  end
  integer bad=0, chk=0;
  always @(negedge clk) if (n>9000) begin
    chk=chk+1; if ({fb,fbp,raw,sd,clip}!=={fbr,2'b00,sdr,clipr}) bad=bad+1;
  end
  always @(posedge clk) n<=n+1;
  initial begin $sdf_annotate("core.sdf",dut); #500 rst_n=1; end
  initial begin
    wait(n==`START); $dumpfile("w.vcd"); $dumpvars(0,dut); $dumpvars(1,tb);
    wait(n==`START+40); $display("checked %0d bad %0d",chk,bad); $finish;
  end
endmodule
"""


def read(path):
    with open(path) as f:
        return f.read()


def gate_level():
    """Run the bench; leaves w.vcd in WORK."""
    os.makedirs(WORK, exist_ok=True)
    src = os.path.join(REPO, "src")
    for name, text in (("tb.v", BENCH),
                       ("rtl.v", read(f"{src}/codec_core.v").replace("module codec_core (", "module codec_rtl (")),
                       ("core.sdf", read(f"{FINAL}/sdf/nom_tt_025C_3v30/codec_core__nom_tt_025C_3v30.sdf"))):
        with open(os.path.join(WORK, name), "w") as f:
            f.write(text)
    lib = os.path.join(os.path.dirname(os.path.dirname(clockgen.STD_CELL_SPICE)), "verilog")
    subprocess.run(["iverilog", "-g2012", "-gspecify", "-DUSE_POWER_PINS", f"-DSTART={START}", "-o", "t.vvp", "-s", "tb",
                    "tb.v", f"{lib}/primitives.v", f"{lib}/{P[:-2]}.v", NETLIST, "rtl.v",
                    *(f"{src}/{m}.v" for m in ("decim", "mult", "i2s_slave"))], cwd=WORK, check=True, stderr=subprocess.DEVNULL)
    r = subprocess.run(["vvp", "t.vvp"], cwd=WORK, check=True, capture_output=True, text=True)
    got = re.search(r"checked (\d+) bad (\d+)", r.stdout)
    if not got or int(got[2]) or int(got[1]) < 5000:
        raise RuntimeError(f"netlist and RTL disagree: {got and got[0]}")
    print(got[0], flush=True)


def bare(name):
    return name.strip().lstrip("\\").strip()


def recording():
    """({net: VCD id}, [(ps, id, value)]) of the netlist's one-bit nets."""
    names, log, scope, t = {}, [], [], 0
    with open(os.path.join(WORK, "w.vcd")) as f:
        for ln in f:
            if ln.startswith("$scope"):
                scope.append(ln.split()[2])
            elif ln.startswith("$upscope"):
                scope.pop()
            elif ln.startswith("$var"):
                q = ln.split()
                if scope == ["tb", "dut"] and q[2] == "1":
                    names[bare(q[4] + (q[5] if q[5] != "$end" else ""))] = q[3]
            elif ln.startswith("#"):
                t = int(ln[1:])
            elif ln[0] in "01xz":
                log.append((t, ln[1:].strip(), ln[0]))
    return names, log


def cells():
    """Extracted netlists of every cell the core uses."""
    used = set(re.findall(P + r"(\w+)\s+(?:\\\S+\s|\w+)\s*\(", read(NETLIST)))
    with ThreadPoolExecutor(4) as e:
        txt = "".join(e.map(stdcell_pex.extract, sorted(used - set(NO_CURRENT))))
    lib = read(clockgen.STD_CELL_SPICE)
    for c in ("endcap", "filltie", "fill_1", "fill_2"):
        m = re.search(rf"(?ims)^\.subckt {P}{c} .*?^\.ends[^\n]*\n", lib)
        txt += m[0] if m else ""
    return txt


def flop_states(lib, sub, used):
    """{(cell, D, Q): {internal node: V}} with the clock low."""
    deck, want = [lib, "Vdd vdd 0 3.3"], []
    for c in used:
        pins = sub[c.lower()]
        ck = "CLKN" if "CLKN" in pins else "CLK"
        body = re.search(rf"(?ims)^\.subckt {c} .*?^\.ends", lib)[0]
        inner = sorted({x for ln in body.splitlines()[1:-1] if ln.startswith("X") for x in ln.split()[1:5]} - set(pins))
        for d in (0, 1):
            for q in (0, 1):
                k = len(want)
                nets = {"D": f"d{k}", "Q": f"q{k}", ck: "ck", "VDD": "vdd", "VNW": "vdd", "VPW": "0", "VSS": "0",
                        "RN": "vdd", "SETN": "vdd"}
                deck += [f"Vd{k} d{k} 0 pwl(0 {3.3 * q} 60n {3.3 * q} 61n {3.3 * d})",
                         f"X{k} " + " ".join(nets[p] for p in pins) + " " + c]
                want.append((c, d, q, k, inner))
    deck += ["Vck ck 0 pwl(0 0 10n 0 10.3n 3.3 40n 3.3 40.3n 0)", ".tran 0.1n 100n",
             ".save " + " ".join(f"v(x{k}.{n.lower()})" for *_, k, i in want for n in i)
             + " " + " ".join(f"v(q{w[3]})" for w in want)]
    d_ = spice.run("\n".join(deck) + "\n")
    out = {}
    for c, d, q, k, inner in want:
        if abs(d_[f"v(q{k})"][-1] - 3.3 * q) > 0.1:
            raise RuntimeError(f"{c} does not hold {q}")
        out[c, d, q] = {n.lower(): float(d_[f"v(x{k}.{n.lower()})"][-1]) for n in inner}
    return out


def transistor_level(periods=5.6):
    """The core's transient from the recorded state: {time, i(vs), v(clk), v(mod_clk)}."""
    names, log = recording()
    rise = lambda n: [t for t, i, x in log if i == names[n] and x == "1"]  # noqa: E731
    clk, gated = rise("clk"), rise("gclk")
    # the clk edge the gate skips: no gclk edge in the 30 ns after it
    skipped = next(j for j, t in enumerate(clk) if j > 3 and not any(t < g < t + 30000 for g in gated))
    t0 = clk[skipped - 1] - 8000       # ps; one whole clk before the skipped edge, clock low
    state, moves, ids = {}, [], {names[n]: n for n in INPUTS}
    for t, i, x in log:
        if t <= t0:
            state[i] = x
        elif i in ids:
            moves.append((t, ids[i], x))
    bit = lambda n: {"VDPWR": 1, "VGND": 0, "1'b0": 0, "1'b1": 1}[n] if n in QUIET else int(state[names[n]])  # noqa: E731
    node = {"VDPWR": "vti", "VGND": "0", "1'b1": "vti", "1'b0": "0"}
    nd = lambda n: node.setdefault(n, f"n{len(node)}")  # noqa: E731

    lib = cells()
    sub = {m[1].lower(): m[2].split() for m in re.finditer(r"(?im)^\.subckt (\S+) (.*)$", lib)}
    kind = lambda c: c[len(P):].rsplit("_", 1)[0]  # noqa: E731
    inst = [(m[1], {a: bare(b) for a, b in re.findall(r"\.(\w+)\s*\(\s*([^()]*?)\s*\)", m[3])})
            for m in re.finditer(rf"({P}\w+)\s+(\\\S+\s|\w+)\s*\((.*?)\);", re.sub(r"//.*", "", read(NETLIST)), re.S)]
    inst = [i for i in inst if kind(i[0]) != "antenna" and i[0].lower() in sub]
    held = flop_states(lib, sub, sorted({c for c, _ in inst if kind(c) in FLOPS}))
    rails = {"VDD": "vti", "VNW": "vti", "VPW": "0", "VSS": "0"}
    deck, ic, flops = [lib, "Vs vti 0 3.3"], ["v(vti)=3.3"], 0
    for j, (c, p) in enumerate(inst):
        deck.append(f"X{j} " + " ".join(nd(p[q]) if p.get(q) else rails.get(q) or f"open{j}_{q}"
                                        for q in sub[c.lower()]) + " " + c)
        if kind(c) in FLOPS:
            flops += 1
            low = bit(p.get("CLK") or p["CLKN"])
            if low:
                raise RuntimeError(f"clock of {c} {j} is high at the start")
            ic += [f"v(x{j}.{n})={x:.4g}" for n, x in held[c, bit(p["D"]), bit(p["Q"])].items()]
    ic += [f"v({k})={3.3 * bit(n):.4g}" for n, k in node.items() if k not in ("vti", "0")]
    spef = read(f"{FINAL}/spef/nom/codec_core.nom.spef")
    name = dict(re.findall(r"(?m)^(\*\d+) (\S+)$", spef.split("*PORTS")[0]))
    caps = [(node[n], float(c)) for i, c in re.findall(r"(?m)^\*D_NET (\*\d+) (\S+)", spef)
            if (n := name[i].replace("\\", "")) in node]
    deck += [f"Cw{i} {n} 0 {c * 1e3:.5g}f" for i, (n, c) in enumerate(caps)]
    print(len(inst), "cells", flops, "flops", round(sum(c for _, c in caps), 1), "pF of wires", flush=True)
    for n in INPUTS:
        pts = [(0, 3.3 * bit(n))]
        for t, m, x in moves:
            if m == n:
                pts += [((t - t0) * 1e-12, pts[-1][1]), ((t - t0) * 1e-12 + 0.4e-9, 3.3 * int(x))]
        deck.append(f"Vin_{n} in_{n} 0 pwl(" + " ".join(f"{a:.6g} {b:g}" for a, b in pts) + f")\nRin_{n} in_{n} {node[n]} 50")
    deck += [f"Vin_{n} {nd(n)} 0 {3.3 * (n == 'rst_n')}" for n in ("rst_n", "adc_bit_ext", "cfg_adc_ext", "cfg_dbg")]
    deck += [f"Cl_{n} {nd(n)} 0 {100 if n in ('adc_fb', 'mod_clk') else 500}f"
             for n in ("adc_fb", "adc_fb_pin", "adc_raw", "adc_sd", "clip", "mod_clk")]
    deck += [".ic " + " ".join(ic[i:i + 12]) for i in range(0, len(ic), 12)]
    want = {"i(vs)": "i", f"v({node['clk']})": "clk", f"v({node['mod_clk']})": "mod_clk"}
    deck += [".options reltol=2e-3 method=gear klu", f".tran 0.05n {periods * T:.6g} uic", ".save " + " ".join(want)]
    d = spice.run_ctl("\n".join(deck) + "\n", list(want), timeout=4 * 3600)
    out = {"time": d["time"], **{v: d[k] for k, v in want.items()}}
    np.savez(os.path.join(WORK, "current.npz"), **out)
    return out


def thin(x, y, points=400):
    """Douglas-Peucker in current, at least 0.05 ns apart."""
    def rdp(a, b, tol):
        r = abs(y[a:b + 1] - np.interp(x[a:b + 1], [x[a], x[b]], [y[a], y[b]]))
        k = int(r.argmax())
        return [a, b] if r[k] < tol else rdp(a, a + k, tol)[:-1] + rdp(a + k, b, tol)
    tol = 0.1
    while len(p := rdp(0, len(x) - 1, tol)) > points:
        tol *= 1.15
    keep, last = [], -1.0
    for j in p:
        t = round(float(x[j]), 2)
        if t - last >= 0.0499 and t < x[-1] - 0.02:
            keep.append((t, float(y[j])))
            last = t
    return keep


def edges(d, key):
    t, v = d["time"] * 1e9, d[key]
    return [(float(t[j]), "rise" if v[j + 1] > v[j] else "fall")
            for j in range(len(t) - 1) if (v[j] - 1.65) * (v[j + 1] - 1.65) < 0]


def write(d):
    t, i = d["time"] * 1e9, -d["i"] * 1e3
    ck = edges(d, "clk")
    t0 = [a for a, k in ck if k == "rise"][1] - 0.43
    period = 4 * T * 1e9
    s = (t >= t0) & (t <= t0 + period)
    x, k = np.unique(np.r_[0, t[s] - t0, period], return_index=True)
    y = np.interp(x + t0, t, i)
    y[0] = 0
    pts = thin(x, y)
    q = []
    for a, how in ck:
        if t0 < a + 0.5 < t0 + period:
            g = np.linspace(a - 0.5, a + 19.8, 4000)
            q.append(np.trapezoid(np.interp(g, t, i), g))
            print(f"{a - t0:7.2f} ns {how} {q[-1]:6.1f} pC, peak {np.interp(g, t, i).max():5.1f} mA")
    print("mod_clk", [(round(a - t0, 2), h) for a, h in edges(d, "mod_clk")])
    a = np.array(pts)
    print(len(pts), "points; charge", round(np.trapezoid(y, x), 1), "pC, as written", round(np.trapezoid(a[:, 1], a[:, 0]), 1))
    with open(CSV, "w") as f:
        f.write("# codec_core supply current over one mod_clk period (4 clk), typical 27 C 3.3 V: every standard cell\n"
                "# extracted (Magic), driven from a gate-level state, ideal supply. Time from 0.43 ns before the clk edge\n"
                f"# that samples the bit. The clock gate skips that edge and the falling edge after it ({q[0]:.1f} and {q[1]:.1f} pC\n"
                f"# are left of {q[2]:.0f} and {q[3]:.0f} pC). Made by core_current.py. ns, mA\n")
        f.writelines(f"{a:.2f},{b:.2f}\n" for a, b in pts)


if __name__ == "__main__":
    if "--write" not in sys.argv:
        gate_level()
        transistor_level()
    with np.load(os.path.join(WORK, "current.npz")) as saved:
        write(dict(saved))
