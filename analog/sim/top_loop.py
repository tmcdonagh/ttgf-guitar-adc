# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""Plan 3 Task 6: the complete analog macro converting a tone, with its drawn wiring.

    .venv/bin/python analog/sim/top_loop.py typical,27,3.3,1,64    # corner,degC,VDD,kick,samples
    .venv/bin/python analog/sim/top_loop.py                        # all RUNS, then the table

One corner takes about a day: put each one on its own line of queue_runs.py's list. Once they are
done, the call without arguments finds them in the cache and writes the table.

Guitar pad to bitstream: input buffer, bypass mux, references, bias, real clock generator and
the modulator, as schematic transistors with every extracted capacitance between nets
(analog_top.wired). -6 dBFS at 1-2 kHz, kT/C noise on. kick=1 adds the digital macro: its
simulated supply current (core_current.csv, 10 % rms at random) out of the tile's supply. The
tile hangs on the board's quiet supply through the network of supply_net(), derived from Tiny
Tapeout's published chip and board, while the guitar and the 1 uF capacitor sit on the board's
ground. The runs go in parallel with one thread
each, are cached in .cache/loop/top-*.npz, and RUNS are summed up in analog/results/top_loop.txt."""
import argparse
import hashlib
import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor

os.environ.setdefault("SIM_THREADS", "1")
import numpy as np  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ANALOG = os.path.dirname(HERE)
sys.path[:0] = [HERE, os.path.join(ANALOG, "blocks"), os.path.join(ANALOG, "layout")]
import analog_top  # noqa: E402
import clockgen  # noqa: E402
import loop_tb as TB  # noqa: E402
import spice  # noqa: E402
import test_analog_top as bench  # noqa: E402

RESULTS = os.path.join(ANALOG, "results", "top_loop.txt")
RUNS = (("typical", 27, 3.3, 1, 64), ("ff", -40, 3.6, 1, 64), ("ss", 125, 3.0, 1, 64))
TB.F0_CYCLES[64] = 3                   # 2250 Hz
LEAD = 12                              # output samples dropped: decimator 7, start-up 2, spare
# Supply path of a 2x2 tile (docs/supply-model.md): derived from public layouts, not measured.
BOND_NH = (1.9, 1.7)                   # VDPWR, VGND: two bond wires each + the board's capacitors
BOND_OHM = 0.15
GRID_OHM = (1.7, 1.5)                  # the chip's supply grid, one of the worse tile positions
CHIP_PF, CHIP_OHM = 500, 0.3           # decoupling cells of the always-on multiplexers
SWITCH_OHM = {("typical", 27): 1.32, ("ff", -40): 0.98, ("ff", 27): 1.15, ("ff", 125): 1.41,
              ("ss", 125): 1.93, ("ss", -40): 1.45,      # TT's power switch tt_pg_3v3_hp_2
              ("fs", 27): 1.55, ("sf", 27): 1.15}        # estimated: a slow / a fast PMOS
CORE_OHM, CORE_PF = 1.0, 70            # codec_core's own capacitance between its rails
# clk edge at the pin -> mod_clk falls; fs and sf: not simulated, as typical (both lines)
CORE_CK2Q_NS = {"typical": 3.1, "ff": 1.8, "ss": 6.1, "fs": 3.1, "sf": 3.1}
KICK_SCALE = {"typical": 1.0, "ff": 1.1, "ss": 1.0, "fs": 1.0, "sf": 1.0}      # charge against the typical waveform
KICK_SPREAD = 0.1                      # sigma of the charge from clk to clk: the data differs
HOLD = 8                               # clock periods in reset before the first bit


def _swap(txt, old, new):
    if txt.count(old) != 1:
        raise RuntimeError(f"test_analog_top.deck changed: no single {old!r}")
    return txt.replace(old, new)


def core_current():
    """[(s, A)]: codec_core's supply current over one mod_clk period, core_current.csv."""
    with open(os.path.join(HERE, "core_current.csv")) as f:
        return [(float(t) * 1e-9, float(i) * 1e-3)
                for t, i in (ln.split(",") for ln in f if not ln.startswith("#"))]


def supply_net(corner, temp):
    """Board supply (vdd, 0) -> bond wires -> half the grid -> chip decoupling -> half the grid,
    and the power switch in VDPWR -> the tile's rails (vti, gti)."""
    (lv, lg), (rv, rg) = BOND_NH, GRID_OHM
    return "\n".join([
        f"Lvt vdd vt1 {lv}n\nRvt1 vt1 vt2 {BOND_OHM + rv / 2:.4g}",
        f"Rvt2 vt2 vti {rv / 2 + SWITCH_OHM[corner, int(temp)]:.4g}",
        f"Lgt 0 gt1 {lg}n\nRgt1 gt1 gt2 {BOND_OHM + rg / 2:.4g}\nRgt2 gt2 gti {rg / 2:.4g}",
        f"Rchip vt2 vt3 {CHIP_OHM}\nCchip vt3 gt2 {CHIP_PF}p"])


def with_kick(txt, corner, temp, vdd):
    """The deck with the macro on the tile's own rails vti / gti, and the digital current there.
    The core's bit register and drivers are transistors: ngspice's event-driven flop next to a
    bouncing supply ends in "timestep too small"."""
    # 0.235 ns: the current's breakpoints lie on a 0.01 ns grid, those of the clocks stay between
    t0 = (HOLD * TB.T + TB.T + TB.T_S - 0.235e-9) % TB.T
    pts = core_current()
    pts.append((TB.T, pts[0][1]))
    pwl = "\n+ ".join(" ".join(f"{t:.11g} {i:.4g}" for t, i in pts[k:k + 6])
                      for k in range(0, len(pts), 6))
    txt = _swap(txt, "Xa vdd 0 ua0 ua1 ua2 ua3 sel pen mod_clk fb bit ",
                "Xa vti gti ua0 ua1 ua2 ua3 sel pen mct fbt bit ")
    late = (CORE_CK2Q_NS[corner] - 2.0) * 1e-9             # the deck's mod_clk has 2.0 ns
    m = re.search(r"^Vmod mod_clk 0 pulse\(0 (\S+) (\S+) ", txt, re.M)
    txt = txt.replace(m[0], f"Vmod mod_clk 0 pulse(0 {m[1]} {float(m[2]) + late:.9g} ")
    txt = re.sub(r"^(Aad|Aff|Afb|\.model abr|\.model dff|\.model dbr).*\n", "", txt, flags=re.M)
    with open(os.path.join(HERE, "core_flop.spice")) as f:
        flop = f.read()
    # the antenna diodes hang on two static pins; with them ss 125 C finds no starting point
    txt, n = re.subn(r"^(XANT |D\d+ .*_06v0 ).*\n", "", txt, flags=re.M)
    assert n in (1, 4)                                     # schematic / extracted transistors
    cell, rails = clockgen.PREFIX, "vti vti gti gti"
    return flop + txt + "\n".join([
        f"Xffb bit sclk fbq {rails} {cell}dffq_1", f"Xfbb fbq fbt {rails} {cell}buf_2",
        supply_net(corner, temp),
        f"Rdig vti cdg {CORE_OHM}\nCdig cdg gti {CORE_PF}p",
        f"Vshape shape 0 dc 0 pwl({pwl}) r=0 td={t0:.11g}",
        f"Vrnd rnd 0 dc 0 trrandom(1 {TB.T / 4:.9g} {t0 + 0.6 * TB.T / 4:.9g} {KICK_SPREAD} 0)",
        f"Bkick vti gti i=v(shape)*(1+v(rnd))*{KICK_SCALE[corner]}",
        # what the digital macro drives sits on the tile's ground, behind a driver's resistance
        "Gmct gti mct mod_clk 0 5m\nRmct mct gti 200\nCmct mct gti 20f",
        "Cfbt fbt gti 20f", ""])


def deck(macro, n_bits, n_out, corner, temp, vdd, kick=0):
    tone = TB.Tone(TB.amp_v(-6.0), TB.f0(n_out)).spice()
    txt = bench.deck(0.0, n_bits, HOLD, macro=macro, vdd=vdd)
    txt = _swap(txt, "Vg ua0 g 0\n", f"Vg gs g dc 0 {tone}\nVkt ua0 gs dc 0 "
                f"trnoise({TB.ktc_sigma_v(temp):.6g} {TB.T:.9g} 0 0)\n")
    if kick:
        txt = _swap(with_kick(txt, corner, temp, vdd), "Eg g 0 xa.vcm 0 1", "Eg g 0 ua2 0 1")
    return txt.replace("reltol=1e-3", "reltol=1e-4 seed=1")


def run(macro, corner, temp, vdd, kick, n_out):
    """(bits, waveforms at the bit instants, seconds of simulation)."""
    n = TB.n_bits(n_out, LEAD)
    txt = deck(macro, n, n_out, corner, temp, vdd, kick)
    key = hashlib.sha256(f"{spice.PDK_VERSION} {corner} {temp} {vdd}\n{txt}".encode()).hexdigest()
    path = os.path.join(TB.CACHE_DIR, f"top-{key[:24]}.npz")
    if not os.path.exists(path):
        os.makedirs(TB.CACHE_DIR, exist_ok=True)       # before the hours of simulation, not after
        t0 = time.time()
        d = spice.run_ctl(txt, bench.VECS, corner=corner, temp=temp, vdd=vdd, timeout=48 * 3600)
        if d["time"][-1] < (HOLD + n - 1) * TB.T:          # ngspice gave up on the way
            msg = f"{corner} {temp} {vdd} kick {kick}: stopped at {d['time'][-1]}"
            print(msg, flush=True)                         # now, not when the other runs end
            raise RuntimeError(msg)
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
    return (f"{corner:8s} {temp:5g} {vdd:4.1f} {'yes' if kick else 'no':>5s} {n_out:8d} {TB.sndr(bits, n_out, LEAD):9.2f} "
            f"{np.abs(x1[s:]).max():9.3f} {1e3 * np.abs(cm[s:]).max():9.1f} {seconds / 3600:8.1f}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="*")
    a = ap.parse_args()
    import staircase                                       # it imports this module
    macro = staircase.drawn()                              # extracted once, also for parallel runs
    todo = [(c, float(t), float(v), int(k), int(n))
            for c, t, v, k, n in (r.split(",") for r in a.runs or [",".join(map(str, r)) for r in RUNS])]
    with ThreadPoolExecutor(len(todo)) as ex:
        done = list(ex.map(lambda q: (*q, *run(macro, *q)), todo))
    text = "\n".join([
        "# The whole analog macro with its drawn wiring: -6 dBFS tone at ua[0]",
        "# (analog/sim/top_loop.py; simulation, not silicon). kT/C noise on, transistor noise off.",
        "# kick: the digital core's supply current, through the supply path of docs/supply-model.md.",
        "# One record scatters by 0.7 dB (1 sigma) at 128 samples and 0.9 dB at 64.",
        "corner   degC   VDD  kick  samples   SNDR dB  |x1| max V  CM1 err mV  sim h",
        *(line(*d) for d in done), ""])
    if not a.runs:
        with open(RESULTS, "w") as f:
            f.write(text)
    print(text)


if __name__ == "__main__":
    main()
