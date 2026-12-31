# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""Distortion of the whole analog macro in half an hour instead of a day.

    .venv/bin/python analog/sim/staircase.py typical 27 3.3 [key=value ...]
    .venv/bin/python analog/sim/staircase.py --report       # analog/results/staircase.txt

The deck of top_loop.py (drawn wiring, real clock generator, the digital core's supply current),
but instead of a tone the input steps through nine DC levels over the range of a -6 dBFS sine, BITS
bits each. Between two bit instants the first integrator moves by gain x (input - feedback). A least
squares fit over all steps of a level gives that move, so the level's error, to a few uV. A polynomial
through the nine levels gives the harmonics of a sine. This sees everything that depends on the
momentary input: switches, buffer, references, amplifier, supply kicks. It does not see noise.

Options:
  mc=N        copy N with random errors in every analog transistor and large capacitor (mismatch())
  late=NS     mod_clk leaves the core NS after its clk edge instead of top_loop.CORE_CK2Q_NS
  load=PF     wires and multiplexer input on each of uo[1] (= adc_fb), uo[3] and uo[5] (= mod_clk),
              driven out of the tile's supply. About 0.25: estimated from the wire lengths. Since
              2026-12-31 uo[1] and uo[3] switch only with ui[2] = 1, so this is the debug mode
  fix=NS      with load=: uo[1] stands still, and uo[3] is a copy clocked NS after the bit register
  pins=PF     with load=: the pads of uo[1] and uo[3] switch PF each to the board's ground
  rs=OHM      resistance in series with the guitar input
  macro=FILE  another netlist of the macro (default: drawn wiring without its resistance)

Every run leaves .cache/stair/<name>.npz; a finished one is not repeated."""
import argparse
import fcntl
import glob
import hashlib
import os
import re
import sys
import time

os.environ.setdefault("SIM_THREADS", "1")
import numpy as np  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import top_loop as T  # noqa: E402

TB, REPO = T.TB, os.path.dirname(os.path.dirname(HERE))
CACHE = os.path.join(REPO, ".cache", "stair")
RESULTS = os.path.join(os.path.dirname(HERE), "results", "staircase.txt")
AMP = TB.amp_v(-6.0)
LEVELS = np.array([-1, -.75, -.5, -.25, 0, .25, .5, .75, 1])      # x AMP; one more level first
BITS = 18
SKIP = 2                               # bits after a step that are not used
# Pelgrom A_VT [V um] of a pair, PDK (fets_mm); the native transistor's is assumed (specs.yaml)
A_VT = {"nfet_03v3": 7.148e-3, "pfet_03v3": 6.66e-3, "nfet_06v0_nvt": 11.55e-3}
A_BETA, CAP_SIGMA = 7e-3, 1e-3         # assumed: um, and per capacitor above 80 fF


def drawn():
    """The macro with its drawn wiring, extracted once for each state of the layout's sources."""
    os.makedirs(CACHE, exist_ok=True)
    src = [p for d in ("blocks", "layout") for p in glob.glob(os.path.join(REPO, "analog", d, "*"))
           if p.endswith((".py", ".cpp", ".spice")) and not os.path.basename(p).startswith("test_")]
    src.append(os.path.join(REPO, "analog", "specs.yaml"))
    h = hashlib.sha256(b"".join(open(p, "rb").read() for p in sorted(src))).hexdigest()
    path = os.path.join(CACHE, f"drawn-{h[:16]}.cir")
    with open(os.path.join(CACHE, "lock"), "w") as lock:          # parallel runs share build/
        fcntl.flock(lock, fcntl.LOCK_EX)
        if not os.path.exists(path):
            import analog_top_layout
            txt = T.analog_top.wired(analog_top_layout.net_caps())
            with open(path + ".tmp", "w") as f:
                f.write(txt)
            os.replace(path + ".tmp", path)
    with open(path) as f:
        return f.read()


def mismatch(txt, seed):
    """The macro with a random threshold and width error on every analog transistor, and a random
    error on every large capacitor. Transmission gates become one subcircuit per instance."""
    rng, copies, out, cell = np.random.default_rng(seed), [], [], ""

    def own(m):
        i = txt.index(f".subckt {m[2]} ")
        new = f"tgc_{len(copies)}"
        copies.append(txt[i:txt.index("\n.ends", i)].replace(f".subckt {m[2]} ", f".subckt {new} ")
                      + f"\n.ends {new}\n")
        return f"{m[1]} {new}"
    body = re.sub(r"(?m)^(X\S+ .*) (tg|tg_s)$", own, txt)
    for ln in ("".join(copies) + body).splitlines():
        if ln.lower().startswith(".subckt"):
            cell = ln.split()[1]
        m = re.match(rf"^(X\S+) (\S+) (\S+) (\S+) (\S+) ({'|'.join(A_VT)}) (.*)$", ln)
        if m and not cell.startswith(("gf180", "decap")):
            p = dict(x.split("=") for x in m[7].split())
            w = float(p["w"][:-1])
            s = 0.5 ** 0.5 / np.sqrt(w * float(p["l"][:-1]) * float(p.get("m", 1)))
            dv, dw = rng.normal() * s * A_VT[m[6]], rng.normal() * s * A_BETA
            size = re.sub(r"\bw=\S+", f"w={w * (1 + dw):.6g}u", m[7], count=1)
            out += [f"{m[1]} {m[2]} mm_{m[1]} {m[4]} {m[5]} {m[6]} {size}",
                    f"Vmm_{m[1]} mm_{m[1]} {m[3]} {dv:.6g}"]
        elif re.match(r"^Cw\d+ [^V ]+ [^V ]+ \S+f$", ln) and float(ln.split()[3][:-1]) > 80:
            c, a, b, v = ln.split()
            out.append(f"{c} {a} {b} {float(v[:-1]) * (1 + CAP_SIGMA * rng.normal()):.6g}f")
        else:
            out.append(ln)
    return "\n".join(out) + "\n"


def with_outputs(txt, load, fix, pins, vdd):
    """What the modulator bit drives besides the loop, see the options. The pad drivers hang on the
    chip's supply (vt2, gt2): the worst case, as TT's pads have supply wires of their own. They
    follow 2 ns later, through an ideal copy that takes no current from the tile."""
    cell, rails = T.clockgen.PREFIX, "vti vti gti gti"
    txt = T._swap(txt, "Cmct mct gti 20f", f"Cmct mct gti {20 + 1e3 * load:g}f")
    src, L = "fbq", []
    if fix is None:
        txt = T._swap(txt, "Cfbt fbt gti 20f", f"Cfbt fbt gti {20 + 1e3 * load:g}f")
    else:
        m = re.search(r"(?m)^Vsclk sclk 0 pulse\((\S+) (\S+) (\S+) (.*)$", txt)
        src = "prq"
        L += [f"Vsclk2 sclk2 0 pulse({m[1]} {m[2]} {float(m[3]) + fix * 1e-9:.9g} {m[4]}",
              f"Xffp fbq sclk2 prq {rails} {cell}dffq_1"]
    L += [f"Xraw {src} raw {rails} {cell}buf_2", f"Craw raw gti {load}p"]
    if pins is not None:
        L += ["Epin pcp gti raw gti 1", "Rpin pcp pin 1k", "Cpin pin gti 2p"]
        for k in (1, 3) if fix is None else (3,):
            on = f"(0.5+0.5*tanh(8*(v(pin,gti)/{vdd}-0.5)))"
            L += [f"Bpu{k} vt2 uo{k} i=0.025*v(vt2,uo{k})*{on}",
                  f"Bpd{k} uo{k} gt2 i=0.025*v(uo{k},gt2)*(1-{on})", f"Cuo{k} uo{k} 0 {pins}p"]
    return txt + "\n".join(L) + "\n"


def deck(macro, corner, temp, vdd, opt):
    n = BITS * (len(LEVELS) + 1)
    late = T.CORE_CK2Q_NS[corner]
    try:
        T.CORE_CK2Q_NS[corner] = float(opt.get("late", late))
        txt = T.deck(macro, n, 64, corner, temp, vdd, 1)
    finally:
        T.CORE_CK2Q_NS[corner] = late
    steps = TB.Steps(tuple(((T.HOLD + BITS * i + 0.5) * TB.T, float(q) * AMP)
                           for i, q in enumerate((0, *LEVELS)))).spice()
    txt, a = re.subn(r"(?m)^Vg gs g dc 0 .*\n(?:\+.*\n)*", f"Vg gs g dc 0 {steps}\n", txt)
    txt, b = re.subn(r"(?m)^Vkt ua0 gs dc 0 trnoise.*\n",
                     f"Rkt ua0 gs {float(opt.get('rs', 1e-3)):g}\n", txt)
    txt, c = re.subn(r"trrandom\(.*?\)", "", txt)
    if (a, b, c) != (1, 1, 1):
        raise RuntimeError(f"top_loop.deck changed: {(a, b, c)}")
    if "load" not in opt:
        return txt
    f = {k: float(opt[k]) if k in opt else None for k in ("load", "fix", "pins")}
    return with_outputs(txt, **f, vdd=vdd)


def moves(o, bit):
    """Least squares fit of the integrator's steps: (move per level, noise covariance, residue).
    Regressors: the nine levels, the feedback bit, and the chopper state (every other bit)."""
    n = len(o)
    i = np.arange(n - 1)
    lev, k = i // BITS, i % BITS
    ok = (lev > 0) & (k >= SKIP) & (k < BITS - 1)
    M = np.column_stack([lev[ok] == j for j in range(1, len(LEVELS) + 1)]
                        + [2.0 * bit[:-1][ok] - 1, (-1.0) ** i[ok]]).astype(float)
    dx = np.diff(o)[ok]
    c = np.linalg.lstsq(M, dx, rcond=None)[0]
    r = dx - M @ c
    return c, np.linalg.inv(M.T @ M) * r.var(), r.std()


def harmonics(c):
    """Amplitudes 1-5 of a sine of amplitude AMP, from the moves at the nine levels."""
    p = np.polyfit(LEVELS, c[:len(LEVELS)], 6)
    f = np.fft.rfft(np.polyval(p, np.sin(2 * np.pi * np.arange(256) / 256)))
    return np.abs(f[1:6]) / 128


def summary(z):
    """dict: HD2-5 [dBc], their sum, the floor of the fit, gain and offset."""
    c, cov, res = moves(z["o"], z["b"])
    h = harmonics(c)
    line = np.polyfit(LEVELS, c[:9], 1)
    rng = np.random.default_rng(0)
    flat = np.r_[np.polyval(line, LEVELS), 0, 0]
    floor = [np.sqrt((harmonics(flat + rng.multivariate_normal(np.zeros(11), cov))[1:] ** 2).sum())
             for _ in range(200)]
    db = lambda v: 20 * np.log10(v / h[0])  # noqa: E731
    return dict(hd=db(h[1:]), sum=db(np.sqrt((h[1:] ** 2).sum())), floor=db(np.median(floor)),
                gain=line[0] / c[9], offset_mv=1e3 * AMP * line[1] / line[0], res_uv=1e6 * res)


def name(corner, temp, vdd, opt):
    tail = "".join(f"_{k}={os.path.basename(str(v))}" for k, v in sorted(opt.items()))
    return f"{corner}_{temp:g}_{vdd:g}{tail}"


def run(corner, temp, vdd, opt):
    if set(opt) - {"mc", "late", "load", "fix", "pins", "rs", "macro"} \
            or "load" not in opt and {"fix", "pins"} & set(opt):
        raise ValueError(f"unknown option, or load= missing, in {opt}")
    os.makedirs(CACHE, exist_ok=True)
    macro = open(opt["macro"]).read() if "macro" in opt else drawn()
    if "mc" in opt:
        macro = mismatch(macro, int(opt["mc"]))
    txt = deck(macro, corner, temp, vdd, opt)
    key = hashlib.sha256(txt.encode()).hexdigest()
    path = os.path.join(CACHE, name(corner, temp, vdd, opt) + ".npz")
    if os.path.exists(path) and str(np.load(path)["key"]) == key:
        return np.load(path)
    t0 = time.time()
    d = T.spice.run_ctl(txt, T.bench.VECS, corner=corner, temp=temp, vdd=vdd, timeout=24 * 3600)
    n = BITS * (len(LEVELS) + 1)
    if d["time"][-1] < (T.HOLD + n - 1) * TB.T:
        raise RuntimeError(f"stopped at {d['time'][-1]}")
    tk = (T.HOLD + np.arange(n)) * TB.T
    v = {k: np.interp(tk, d["time"], d[k]) for k in T.bench.VECS}
    np.savez(path + ".tmp.npz", o=v["v(xa.o1p)"] - v["v(xa.o1n)"], b=v["v(bit)"] > vdd / 2, key=key,
             vcm=v["v(xa.vcm)"], seconds=time.time() - t0)
    os.replace(path + ".tmp.npz", path)
    return np.load(path)


def line(label, z):
    s = summary(z)
    return (f"{label:34s} " + " ".join(f"{v:7.1f}" for v in s["hd"]) + f" {s['sum']:8.1f} "
            f"{s['floor']:7.1f} {s['gain']:8.5f} {s['offset_mv']:8.3f} {float(z['seconds']) / 60:6.0f}")


HEAD = ["# Staircase test of the whole analog macro (analog/sim/staircase.py; simulation, not silicon).",
        "# Harmonics of a -6 dBFS sine in dBc; floor: what the fit gives for a perfect macro; gain:",
        "# input over feedback; offset at the input. The seven corners without options (typical, ff, ss) use the",
        "# digital core of 2026-12-31, all other rows the one before it.",
        f"{'run':34s}     HD2     HD3     HD4     HD5  HD2-5 sum  floor     gain  off [mV]    min"]


def report():
    rows = [line(os.path.basename(p)[:-4], np.load(p))
            for p in sorted(glob.glob(os.path.join(CACHE, "*.npz"))) if not os.path.basename(p).startswith("powerup") and ".tmp" not in p]
    with open(RESULTS, "w") as f:
        f.write("\n".join([*HEAD, *rows, ""]))
    print("\n".join([*HEAD, *rows]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("point", nargs="*")
    ap.add_argument("--report", action="store_true")
    a = ap.parse_args()
    if a.report:
        return report()
    corner, temp, vdd = a.point[0], float(a.point[1]), float(a.point[2])
    opt = dict(x.split("=", 1) for x in a.point[3:])
    print("\n".join([*HEAD[-1:], line(name(corner, temp, vdd, opt), run(corner, temp, vdd, opt))]))


if __name__ == "__main__":
    main()
