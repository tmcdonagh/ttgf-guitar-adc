# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""Does the whole analog macro start from 0 V?

    .venv/bin/python analog/sim/powerup.py typical 27 3.3 [vcm]      # appends to results/powerup.txt

Every other simulation starts from a computed operating point; the chip starts with nothing charged.
Two ways up, both without an operating point (every node and capacitor at 0 V):
  (default)  the supply rises in 5 us with the clock already running; VCM follows with 5 us.
  vcm        the supply is up from 0.1 us on and the loop is clocked with VCM still near 0 V for
             30 us: on the board VCM takes 0.3 s, 2 million clocks. Then VCM rises within 5 us.
The board's 1 uF would take hours to simulate, so 100 pF stands in for it: the rise is 10,000 x
faster, but slow against the clock and the amplifiers. After that the input steps through
-0.45, 0 and +0.45 V. It has started when the bit stream's mean follows, and the integrators and
their common modes are back in their usual range."""
import os
import re
import sys
import time

os.environ.setdefault("SIM_THREADS", "1")
import numpy as np  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import staircase  # noqa: E402
import top_loop as T  # noqa: E402

TB = T.TB
LEVELS, BITS = (-0.45, 0.0, 0.45), 64
RESULTS = os.path.join(os.path.dirname(HERE), "results", "powerup.txt")
FULL_SCALE = 1.8                       # V, VREFP - VREFN at 3.3 V


def deck(macro, vdd, vcm_late):
    hold = 0
    wait = round((60e-6 if vcm_late else 35e-6) / TB.T)          # bits before the first level
    n = wait + BITS * len(LEVELS)
    txt = T.bench.deck(0.0, n, hold, macro=macro, vdd=vdd)
    up = "0 0 0.1u" if vcm_late else "0 0 5u"
    txt = T._swap(txt, "Vdd vdd 0 {vdd}", f"Vdd vdd 0 pwl({up} {vdd})")
    txt = re.sub(r"(?m)^Cext padx mid \S+\nVmid mid 0 \S+$",
                 "Cext padx 0 100p" + ("\nShold padx 0 late 0 sh"
                                       "\n.model sh sw vt=0.5 vh=0 ron=10 roff=1e12"
                                       "\nVlate late 0 pwl(0 1 30u 1 30.01u 0)" if vcm_late else ""), txt)
    steps = " ".join(f"{(wait + BITS * i) * TB.T + (1e-9 if i else 0):.9g} {q} "
                     f"{(wait + BITS * (i + 1)) * TB.T:.9g} {q}" for i, q in enumerate(LEVELS))
    txt = T._swap(txt, "Vg ua0 g 0\n", f"Vg ua0 g dc 0 pwl(0 0 {(wait - 1) * TB.T:.9g} 0 {steps})\n")
    # the clocks and the input must not be higher than the supply while it rises
    for src in ("Vmod mod_clk", "Vsclk sclk"):
        name = src.split()[1]
        txt = T._swap(txt, f"{src} 0 ", f"{src.split()[0]} {name}i 0 ")
        txt += f"B{name} {name}x 0 v=v({name}i)*v(vdd)/{vdd}\nR{name} {name}x {name} 100\n"
    txt, k = re.subn(r"(?m)^(\.tran .*)$", r"\1 uic", txt)
    assert k == 1
    return txt, wait, n


def run(corner, temp, vdd, vcm_late):
    macro = staircase.drawn()
    txt, wait, n = deck(macro, vdd, vcm_late)
    t0 = time.time()
    d = T.spice.run_ctl(txt, T.bench.VECS, corner=corner, temp=temp, vdd=vdd, timeout=24 * 3600)
    if d["time"][-1] < (n - 1) * TB.T:
        raise RuntimeError(f"stopped at {d['time'][-1]}")
    tk = np.arange(n) * TB.T
    v = {k: np.interp(tk, d["time"], d[k]) for k in T.bench.VECS}
    np.savez(os.path.join(staircase.CACHE, f"powerup-{corner}_{temp:g}_{vdd:g}_{int(vcm_late)}"), **v)
    x1 = v["v(xa.o1p)"] - v["v(xa.o1n)"]
    cm = [0.5 * (v[f"v(xa.o{k}p)"] + v[f"v(xa.o{k}n)"]) - v["v(xa.vcm)"] for k in (1, 2)]
    fs = FULL_SCALE * vdd / 3.3
    out, ok = [], True
    for i, q in enumerate(LEVELS):
        s = slice(wait + BITS * i + 16, wait + BITS * (i + 1))
        mean = fs * np.mean(2.0 * (v["v(bit)"][s] > vdd / 2) - 1)
        worst = [np.abs(c[s]).max() for c in cm]
        out.append(f"{q:+.2f}->{mean:+.3f}")
        # 48 bits resolve about 2 / 48 of full scale
        ok &= bool(abs(mean - q) < 0.1 and np.abs(x1[s]).max() < 1.4 and max(worst) < 0.2)
    s = slice(wait, n)
    return (f"{corner:8s} {temp:4g} {vdd:4.1f} {'vcm late' if vcm_late else 'together':9s} "
            f"{'starts' if ok else 'DOES NOT START':15s} {' '.join(out)}  VCM {v['v(xa.vcm)'][-1]:.3f} V, "
            f"|x1| {np.abs(x1[s]).max():.2f} V, CM {1e3 * max(np.abs(c[s]).max() for c in cm):.0f} mV, "
            f"{(time.time() - t0) / 60:.0f} min")


if __name__ == "__main__":
    c, t, v = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
    text = run(c, t, v, "vcm" in sys.argv[4:])
    print(text)
    new = not os.path.exists(RESULTS)
    with open(RESULTS, "a") as f:
        if new:
            f.write("# Start of the whole analog macro from 0 V (analog/sim/powerup.py; simulation).\n"
                    "# input -> mean of the bit stream [V], after the start\n")
        f.write(text + "\n")
