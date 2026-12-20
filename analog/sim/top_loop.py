# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""Plan 3 Task 6: the complete analog macro converting a tone, with its drawn wiring.

    .venv/bin/python analog/sim/top_loop.py [typical,27,3.3,0,128 ...]   # corner,degC,VDD,kick,samples

Guitar pad to bitstream: input buffer, bypass mux, references, bias, real clock generator and
the modulator, as schematic transistors with every extracted capacitance between nets
(analog_top.wired). -6 dBFS at 1-2 kHz, kT/C noise on. kick=1 adds the digital macro: every clk edge takes KICK_PC of charge (its sign-off power over
VDPWR and the clock, all of it at the edge, +-25 % at random) out of the tile's supply. Tile and
analog macro hang on the quiet outside supply through RAIL_OHM + RAIL_NH in each rail (ASSUMED:
TT's power switch, grid, bond wire), while the guitar and the 1 uF capacitor sit on the outside
ground. The runs go in parallel with one thread
each, are cached in .cache/loop/top-*.npz, and are summed up in analog/results/top_loop.txt."""
import argparse
import hashlib
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor

os.environ.setdefault("SIM_THREADS", "1")
import numpy as np  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ANALOG = os.path.dirname(HERE)
sys.path[:0] = [HERE, os.path.join(ANALOG, "blocks"), os.path.join(ANALOG, "layout")]
import analog_top  # noqa: E402
import loop_tb as TB  # noqa: E402
import spice  # noqa: E402
import test_analog_top as bench  # noqa: E402

RESULTS = os.path.join(ANALOG, "results", "top_loop.txt")
RUNS = (("typical", 27, 3.3, 0, 128), ("ss", 125, 3.0, 0, 128),
        ("typical", 27, 3.3, 0, 64), ("typical", 27, 3.3, 1, 64))
TB.F0_CYCLES[64] = 3                   # 2250 Hz
LEAD = 12                              # output samples dropped: decimator 7, start-up 2, spare
KICK_PC, KICK_NS = 140, 3.0            # codec_core: 11.2 mW at 24.576 MHz and 3.3 V
RAIL_OHM, RAIL_NH, TILE_PF = 1.0, 1.0, 60
HOLD = 8                               # clock periods in reset before the first bit


def _swap(txt, old, new):
    if txt.count(old) != 1:
        raise RuntimeError(f"test_analog_top.deck changed: no single {old!r}")
    return txt.replace(old, new)


def with_kick(txt, vdd):
    """The deck with the macro on the tile's own rails vti / gti, and the digital current there."""
    t_clk, peak = TB.T / 4, 2 * KICK_PC * 1e-12 / (KICK_NS * 1e-9)
    edge = HOLD * TB.T + TB.T + TB.T_S                     # first sampling clk edge; current 0.4 ns later
    txt = _swap(txt, "Xa vdd 0 ua0 ua1 ua2 ua3 sel pen mod_clk fb bit ",
                "Xa vti gti ua0 ua1 ua2 ua3 sel pen mct fbt bit ")
    return txt + "\n".join([
        f"Lvt vdd vti1 {RAIL_NH}n\nRvt vti1 vti {RAIL_OHM}",
        f"Lgt 0 gti1 {RAIL_NH}n\nRgt gti1 gti {RAIL_OHM}",
        f"Ctile vti gti {TILE_PF}p",
        f"Vshape shape 0 pulse(0 {peak:.6g} {edge % t_clk + 0.4e-9:.9g} {KICK_NS / 3:.4g}n "
        f"{KICK_NS * 2 / 3:.4g}n 1p {t_clk:.9g})",
        f"Vrnd rnd 0 dc 0 trrandom(1 {t_clk:.9g} {0.6 * t_clk:.9g} 0.25 0)",
        "Bkick vti gti i=v(shape)*(1+v(rnd))",
        # what the digital macro drives sits on the tile's ground, behind a driver's resistance
        "Emct mct1 gti mod_clk 0 1\nRmct mct1 mct 200\nCmct mct gti 20f",
        "Efbt fbt1 gti fb 0 1\nRfbt fbt1 fbt 200\nCfbt fbt gti 20f", ""])


def deck(macro, n_bits, n_out, temp, vdd, kick=0):
    tone = TB.Tone(TB.amp_v(-6.0), TB.f0(n_out)).spice()
    txt = bench.deck(0.0, n_bits, HOLD, macro=macro, vdd=vdd)
    txt = _swap(txt, "Vg ua0 g 0\n", f"Vg gs g dc 0 {tone}\nVkt ua0 gs dc 0 "
                f"trnoise({TB.ktc_sigma_v(temp):.6g} {TB.T:.9g} 0 0)\n")
    if kick:
        txt = _swap(with_kick(txt, vdd), "Eg g 0 xa.vcm 0 1", "Eg g 0 ua2 0 1")
    return txt.replace("reltol=1e-3", "reltol=1e-4 seed=1")


def run(macro, corner, temp, vdd, kick, n_out):
    """(bits, waveforms at the bit instants, seconds of simulation)."""
    n = TB.n_bits(n_out, LEAD)
    txt = deck(macro, n, n_out, temp, vdd, kick)
    key = hashlib.sha256(f"{spice.PDK_VERSION} {corner} {temp} {vdd}\n{txt}".encode()).hexdigest()
    path = os.path.join(TB.CACHE_DIR, f"top-{key[:24]}.npz")
    if not os.path.exists(path):
        t0 = time.time()
        d = spice.run_ctl(txt, bench.VECS, corner=corner, temp=temp, vdd=vdd, timeout=48 * 3600)
        if d["time"][-1] < (HOLD + n - 1) * TB.T:          # ngspice gave up on the way
            raise RuntimeError(f"{corner} {temp} {vdd} kick {kick}: stopped at {d['time'][-1]}")
        tk = (HOLD + np.arange(n)) * TB.T
        v = {k: np.interp(tk, d["time"], d[k]).astype(np.float32) for k in bench.VECS}
        np.savez_compressed(path + ".tmp.npz", seconds=time.time() - t0, **v)
        os.replace(path + ".tmp.npz", path)
    z = np.load(path)
    return (z["v(bit)"] > vdd / 2).astype(np.int8), z, float(z["seconds"])


def line(corner, temp, vdd, kick, n_out, bits, z, seconds):
    x1 = z["v(xa.o1p)"] - z["v(xa.o1n)"]
    cm = 0.5 * (z["v(xa.o1p)"] + z["v(xa.o1n)"]) - z["v(xa.vcm)"]
    s = LEAD * 128
    return (f"{corner:8s} {temp:5g} {vdd:4.1f} {KICK_PC * kick:5g} {n_out:8d} {TB.sndr(bits, n_out, LEAD):9.2f} "
            f"{np.abs(x1[s:]).max():9.3f} {1e3 * np.abs(cm[s:]).max():9.1f} {seconds / 3600:8.1f}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="*", default=[",".join(map(str, r)) for r in RUNS])
    a = ap.parse_args()
    import analog_top_layout
    macro = analog_top.wired(analog_top_layout.net_caps())
    todo = [(c, float(t), float(v), int(k), int(n))
            for c, t, v, k, n in (r.split(",") for r in a.runs)]
    with ThreadPoolExecutor(len(todo)) as ex:
        done = list(ex.map(lambda q: (*q, *run(macro, *q)), todo))
    text = "\n".join([
        "# The whole analog macro with its drawn wiring: -6 dBFS tone at ua[0]",
        "# (analog/sim/top_loop.py; simulation, not silicon). kT/C noise on, transistor noise off.",
        "# One record scatters by 1.9 dB (1 sigma) at 128 samples and 2.4 dB at 64, and 64 reads ~3 dB high.",
        "corner   degC   VDD kick pC samples   SNDR dB  |x1| max V  CM1 err mV  sim h",
        *(line(*d) for d in done), ""])
    with open(RESULTS, "w") as f:
        f.write(text)
    print(text)


if __name__ == "__main__":
    main()
