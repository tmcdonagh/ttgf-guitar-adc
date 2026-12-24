# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""Transistor-level modulator loop testbench (Plan 2 Task 8).

    from loop_tb import simulate, sndr, Tone, Steps
    bits = simulate(Tone(amp_v(-6), f0(256)), n_bits(256), "typical", 27, clocks="ideal")
    sndr(bits, 256)                  # dB, through model.decimator.decimate + snr_db_pcm

Record lengths (ruling R20; the brief's 2048 output samples cost ~21-35 h per run): n_out
decimated samples after N_LEAD dropped ones, tone f0(n_out) coherent in the record.

The deck: the `dsm` subckt (analog/blocks/modulator.py) with
- the real bias block (bias.netlist(), ibn_ota1 -> ibias, ibn_ota2 -> ibias2) and the real
  refs block (ladder, VCM divider, Kelvin pad pair) with refs.pad_path_r_ohm and
  refs.vcm_ext_uf_min on vcm_pad (ruling R8 network), VDD an ideal {vdd} source;
- vinn = the refs block's internal vcm node (Cs1n samples VCM, as on the chip), and
  vinp = v(vcm) + u(t) (+ kT/C noise), u = the differential input in volts (FS =
  loop.fs_vpk_diff). cm_v != 0 adds cm_v to BOTH inputs (an ideal E-source on vinn then);
- mod_clk ideal at loop.fs_hz with clockgen.edge_ns edges, arriving clockgen.modclk_delay_ns
  after the codec_core clk edge (Task 7 divider_model): the codec samples `bit` at that clk
  edge and adc_fb changes clockgen.modclk_delay_ns + clockgen.fb_skew_ns after it. The
  codec_core flop is an XSPICE d_dff (adc_bridge in, dac_bridge out with edge_ns edges);
  `bit` carries comparator.load_ff.
- clocks="ideal": the nine phase inputs are ideal PULSE sources timed from the mod_clk
  edges with the R16 50 % maximums (clockgen.nonoverlap_ns_max, clockgen.advance_ns_max):
  at a mod_clk fall p1 falls, p1d falls `adv` later, p2 rises `no` after that and p2d `adv`
  after p2 (and the mirror image at a rise); cmp_clk = p1. That is the shortest window the
  clockgen spec allows (p2d on -> p2 off = T/2 - no - 2 adv = 67.4 ns).
  clocks="clkgen": the real std-cell clkgen inside dsm.

Time origin: codec_core samples `bit` at t_k = k T + T_S (T = 1/loop.fs_hz). ngspice runs
with `.options interp` and tstep = T, so the stored points are t = k T, 1 ns before each
sampling edge (q is stable from clockgen.setup_ns_min before it): bit k = v(bit)(k T) > VDD/2,
x1 / x2 there are the integrator states at the end of phi1 (what the comparator read).

kT/C (noise=True): an ngspice trnoise source in series with vinp, new value every T, sigma^2
= 4 k T_K (1 + Cdac1/Cs1) / Cs1 (both sides, sampling + integrating phase, Cs1 and Cdac1:
docs/analog-arch.md noise budget, 16.8 uV in band at 27 C). trnoise interpolates linearly
between its points; sampled at a fixed phase that is a 2-tap average of white samples,
whose gain at in-band frequencies (<< fs) is 1, so the in-band PSD is exact. int2's kT/C is
first-order shaped by int1 and neglected. Nothing else is noisy (OTA noise: test_loop.py
adds it analytically, ruling R15).

Bits are cached by a hash of the deck (CACHE_DIR, override with env LOOP_CACHE): the
pytest run and `python analog/sim/test_loop.py` (results) share the hour-long runs.
"""
from __future__ import annotations

import hashlib
import math
import os
import sys
import time
from dataclasses import dataclass

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ANALOG = os.path.dirname(HERE)
REPO = os.path.dirname(ANALOG)
sys.path[:0] = [HERE, ANALOG, os.path.join(ANALOG, "blocks"), REPO]

import specs  # noqa: E402
import spice  # noqa: E402
import bias  # noqa: E402
import inbuf  # noqa: E402
import modulator  # noqa: E402
import clockgen  # noqa: E402
import refs  # noqa: E402
from model.analysis import sinad_db_coherent, snr_db_pcm  # noqa: E402
from model.decimator import decimate  # noqa: E402

S = specs.load()
FS_MOD = S["loop.fs_hz"]
T = 1 / FS_MOD
T_EDGE = S["clockgen.edge_ns"] * 1e-9
# The loop runs of Task 8 predate the half clk between the bit's sampling edge and mod_clk
# (clockgen.modclk_delay_ns). It moves only the reading of a bit that has long settled and an adc_fb
# the DAC switches still ignore, so they stay valid; the new number here would orphan them. Drop
# with the next campaign. The whole macro (test_analog_top.deck) has the real timing: CHIP_SHIFT.
MOD_DLY, FB_SKEW = 2.0e-9, 1.5e-9
CHIP_SHIFT = S["clockgen.modclk_delay_ns"] * 1e-9 - MOD_DLY
T_S = 1e-9                        # codec sampling edge, after the stored point k T
T_FALL0 = T_S + MOD_DLY           # first mod_clk fall at the analog block
T_NO = S["clockgen.nonoverlap_ns_max"] * 1e-9
T_ADV = S["clockgen.advance_ns_max"] * 1e-9
FS_OUT = FS_MOD / 128             # decimator output rate (48 kHz)
N_OUT = 2048                      # default record (the brief's); R20 runs use shorter ones
N_LEAD = 32                       # output samples dropped: decimator settling (group delay
                                  # 7) + loop / CMFB start-up
F0_CYCLES = {2048: 43, 1024: 21, 256: 5, 128: 3}   # odd cycle counts -> ~1 kHz tones
BAND = (S["loop.band_lo_hz"], S["loop.band_hi_hz"])
FS_V = S["loop.fs_vpk_diff"]
K_B = 1.380649e-23
# The pad resistors as simulated by the campaign. Task 12 redrew them 2.35 x 1.0 um at the same
# 500 ohm; taking the new size here would orphan the cached runs. Drop with the next campaign.
REFS_PAR = dict(rpad_w=2.0, rpad_l=0.82)
CACHE_DIR = os.environ.get("LOOP_CACHE", os.path.join(REPO, ".cache", "loop"))
RELTOL = 1e-4                     # ruling R20: 1e-3 if test_reltol_choice holds (see below)
VECS = ("v(bit)", "v(xm.o1p)", "v(xm.o1n)", "v(xm.o2p)", "v(xm.o2n)", "v(vcm)")


def n_bits(n_out: int = N_OUT, lead: int = N_LEAD) -> int:
    return (n_out + lead) * 128


def f0(n_out: int = N_OUT) -> float:
    """Coherent ~1 kHz tone of an n_out-sample record: 1007.8 / 984.4 / 937.5 / 1125 Hz."""
    return F0_CYCLES[n_out] * FS_OUT / n_out


# ---------------------------------------------------------------- inputs (u in volts, diff)
@dataclass(frozen=True)
class Tone:
    amp_v: float
    f_hz: float
    phase_deg: float = 0.0

    def __call__(self, t):
        return self.amp_v * np.sin(2 * np.pi * self.f_hz * np.asarray(t)
                                   + math.radians(self.phase_deg))

    def spice(self) -> str:
        return f"sin(0 {self.amp_v:.9g} {self.f_hz:.9g} 0 0 {self.phase_deg:.6g})"


@dataclass(frozen=True)
class Steps:
    """Piecewise-constant u: (t_start, volts) pairs, edge_ns ramps; 0 before the first."""
    points: tuple

    def __call__(self, t):
        t = np.asarray(t, dtype=float)
        u = np.zeros_like(t)
        for ts, v in self.points:
            u = np.where(t >= ts, v, u)
        return u

    def spice(self) -> str:
        pts, prev = ["0 0"], 0.0
        for ts, v in self.points:
            pts += [f"{max(ts, 0):.9g} {prev:.9g}", f"{ts + T_EDGE:.9g} {v:.9g}"]
            prev = v
        return f"pwl({' '.join(pts)})"


def _sources(vin_fn):
    """vin_fn: a Tone / Steps (or a tuple of them, summed in series)."""
    fns = vin_fn if isinstance(vin_fn, tuple) else (vin_fn,)
    for f in fns:
        if not hasattr(f, "spice"):
            raise TypeError(f"vin_fn {f!r}: use Tone / Steps (or a tuple of them)")
    return fns


def ktc_sigma_v(temp_c: float) -> float:
    """Per-sample input-referred kT/C (V rms, differential) of int1 (Cs1 + Cdac1)."""
    cs, cd = S["loop.cs_ff"] * 1e-15, S["loop.cdac_ff"] * 1e-15
    return math.sqrt(4 * K_B * (temp_c + 273.15) * (1 + cd / cs) / cs)


# ---------------------------------------------------------------- clocks
def _pulse(t_on, t_off, vdd, inv=False):
    """Periodic (T) high from t_on to t_off (absolute, any period); inv = the complement."""
    a, b = t_on % T, t_off % T
    hi, lo = (0, vdd) if inv else (vdd, 0)
    if a < b:      # low at t = 0
        return (f"pulse({lo} {hi} {a - T_EDGE / 2:.9g} {T_EDGE:.3g} {T_EDGE:.3g} "
                f"{b - a - T_EDGE:.9g} {T:.9g})")
    return (f"pulse({hi} {lo} {b - T_EDGE / 2:.9g} {T_EDGE:.3g} {T_EDGE:.3g} "
            f"{a - b - T_EDGE:.9g} {T:.9g})")


def ideal_phase_times():
    """(on, off) of each phase within one period [s], from the mod_clk fall tf / rise tr."""
    tf, tr = T_FALL0, T_FALL0 + T / 2
    return {"p1": (tr + T_ADV + T_NO, tf + T), "p1d": (tr + 2 * T_ADV + T_NO, tf + T + T_ADV),
            "p2": (tf + T_ADV + T_NO, tr), "p2d": (tf + 2 * T_ADV + T_NO, tr + T_ADV)}


def _clock_lines(clocks, vdd):
    L = [f"Vmod mod_clk 0 pulse({vdd} 0 {T_FALL0 - T_EDGE / 2:.9g} {T_EDGE:.3g} "
         f"{T_EDGE:.3g} {T / 2 - T_EDGE:.9g} {T:.9g})",
         f"Vsclk sclk 0 pulse(0 {vdd} {T_S - T_EDGE / 2:.9g} {T_EDGE:.3g} {T_EDGE:.3g} "
         f"{T / 2 - T_EDGE:.9g} {T:.9g})"]
    if clocks == "ideal":
        for ph, (a, b) in ideal_phase_times().items():
            L += [f"V{ph} {ph} 0 {_pulse(a, b, vdd)}",
                  f"V{ph}b {ph}b 0 {_pulse(a, b, vdd, inv=True)}"]
        L.append("Ecmp cmp_clk 0 p1 0 1")
    return L


def _codec_flop(vdd):
    """codec_core: bit sampled on the clk edge (sclk rise), adc_fb out after mod_clk delay +
    fb skew (XSPICE)."""
    return ["Aad [bit sclk] [bitd sclkd] abr",
            f".model abr adc_bridge(in_low={0.4 * vdd:.4g} in_high={0.6 * vdd:.4g})",
            "Aff bitd sclkd NULL NULL fbd fbdn dff",
            f".model dff d_dff(clk_delay={MOD_DLY + FB_SKEW:.4g} set_delay=1n reset_delay=1n)",
            "Afb [fbd] [fb] dbr",
            f".model dbr dac_bridge(out_low=0 out_high={vdd:.4g} t_rise={T_EDGE:.3g} "
            f"t_fall={T_EDGE:.3g})",
            f"Cbit bit 0 {S['comparator.load_ff']}f"]


# ---------------------------------------------------------------- deck
def deck(vin_fn, n: int, temp: float = 27, clocks: str = "ideal", vdd: float = 3.3,
         noise: bool = True, seed: int = 1, cm_v: float = 0.0, force=None,
         reltol: float | None = None, opts: str = "", front: str = "direct") -> str:
    """force: None, or (t_release, {"o1p": v, ...}) to clamp dsm internal nodes to ideal
    voltages through 100 ohm until t_release (test_loop_recovers_from_rail).
    front="inbuf" (Task 9): the stimulus (v(vcm) + u + kT/C) drives the guitar buffer
    (inbuf.py, real bias ibn_inbuf) instead of vinp; its output reaches vinp through the
    ui[5] bypass mux (sel = 0), with inbuf.cl_ff - loop.cs_ff of routing at the buffer
    output. front="direct" (default) leaves the deck text, and so the cache key, unchanged."""
    if front not in ("direct", "inbuf"):
        raise ValueError(f"front {front!r} (want 'direct' or 'inbuf')")
    fns = _sources(vin_fn)
    reltol = reltol or RELTOL
    t_stop = (n - 1) * T + T / 4
    ports = list(modulator.PORTS) + (list(modulator.PHASE_PORTS) if clocks == "ideal" else [])
    vinn = "vcm" if cm_v == 0 else "vinn"
    conn = {"vdd": "vdd", "vss": "0", "vinp": "vinp", "vinn": vinn, "vrefp": "vrefp",
            "vcm": "vcm", "vrefn": "vrefn", "mod_clk": "mod_clk", "bit": "bit",
            "ibias": "ib1", "ibias2": "ib2", "fb": "fb"}
    n_bias = 2 if front == "direct" else 3
    include, mod = modulator.INCLUDE, modulator.netlist(clocks)
    if clocks == "ideal":
        # only dacsel uses standard cells here, clkgen is defined but not instantiated: the
        # text as it was before Task 12 keeps the cache keys valid. Drop with REFS_PAR.
        include = clockgen.INCLUDE_BARE
        mod = mod.replace(clockgen.netlist(), clockgen.netlist(("dlyd_1", "dlyb_1"), ("dlyd_1",)))
    L = [include, mod, refs.netlist(**REFS_PAR),
         bias.netlist(outputs=bias.OUTPUTS[:n_bias]),
         "Vdd vdd 0 {vdd}",
         "Xr vdd 0 vrefp vcm vrefn vcm_pad refs",
         f"Rpath vcm_pad padx {S['refs.pad_path_r_ohm']}",
         f"Cext padx 0 {S['refs.vcm_ext_uf_min']}u",
         "Xb vdd 0 ib1 ib2 bias" if front == "direct" else "Xb vdd 0 ib1 ib2 ib3 bias",
         "Xm " + " ".join(conn.get(p, p) for p in ports) + " " + modulator.NAME,
         # vinp = v(vcm) + cm + u (+ kT/C): series sources on an ideal copy of vcm
         "Evp vp0 0 vcm 0 1"]
    node = "vp0"
    if cm_v:
        L += [f"Vcmp vpc {node} dc {cm_v:.9g}", "Evn vinn_e 0 vcm 0 1",
              f"Vcmn vinn vinn_e dc {cm_v:.9g}"]
        node = "vpc"
    for i, f in enumerate(fns):
        L.append(f"Vu{i} vu{i} {node} dc 0 {f.spice()}")
        node = f"vu{i}"
    vin = "vinp" if front == "direct" else "gin"
    if noise:
        L.append(f"Vkt {vin} {node} dc 0 trnoise({ktc_sigma_v(temp):.6g} {T:.9g} 0 0)")
    else:
        L.append(f"Vkt {vin} {node} dc 0")
    if front == "inbuf":
        L += [inbuf.netlist(), "Xin vdd 0 gin bout vcm vdd 0 ib3 inbuf",
              f"Crt bout 0 {S['inbuf.cl_ff'] - S['loop.cs_ff']:g}f",
              "Xmx vdd 0 bout vcm 0 vinp inmux"]
    L += _clock_lines(clocks, vdd) + _codec_flop(vdd)
    # CMFB start: ideal CMFB on each ctl until t_init (test_ota.py), then the SC CMFB alone
    t_init = 2 * T
    L += [f"Vswi swi 0 pwl(0 1 {t_init:.6g} 1 {t_init + T_EDGE:.6g} 0)",
          ".model swinit sw vt=0.5 vh=0 ron=100 roff=1e15"]
    for k, ib in ((1, "ib1"), (2, "ib2")):
        L += [f"Bci{k} cinit{k} 0 v=v({ib})+0.5*(v(xm.o{k}p)+v(xm.o{k}n))-v(vcm)",
              f"Sci{k} xm.ctl{k} cinit{k} swi 0 swinit"]
    if force:
        t_rel, nodes = force
        L += [f"Vswf swf 0 pwl(0 1 {t_rel:.6g} 1 {t_rel + T_EDGE:.6g} 0)"]
        for nd, v in nodes.items():
            L += [f"Vf_{nd} f_{nd} 0 {v:.6g}", f"Sf_{nd} xm.{nd} f_{nd} swf 0 swinit"]
    L += [f".options interp reltol={reltol:g} seed={seed} {opts}".rstrip(),
          f".tran {T:.9g} {t_stop:.9g}",
          ".save " + " ".join(VECS)]
    return "\n".join(L) + "\n"


def _key(txt, corner, temp, vdd):
    h = hashlib.sha256(f"{spice.PDK_VERSION}\n{corner}\n{temp}\n{vdd}\n{txt}".encode())
    return h.hexdigest()[:24]


class Pending(LookupError):
    """CACHE_ONLY is set and this run is not in the cache yet."""


CACHE_ONLY = False      # write_results: report missing runs as PENDING instead of simulating


def simulate_full(vin_fn, n: int, corner: str = "typical", temp: float = 27,
                  clocks: str = "ideal", vdd: float = 3.3, cache: bool = True,
                  timeout: float = 48 * 3600, **kw) -> dict:
    """Run the deck; dict with bits (int8, n), x1 / x2 (diff V at k T), cm1 / cm2 (output CM),
    vcm, runtime_s (of the simulation that produced it), cached (bool)."""
    txt = deck(vin_fn, n, temp, clocks, vdd, **kw)
    path = os.path.join(CACHE_DIR, _key(txt, corner, temp, vdd) + ".npz")
    if cache and os.path.exists(path):
        z = np.load(path)
        return {**{k: z[k] for k in z.files}, "runtime_s": float(z["runtime_s"]),
                "cached": True}
    if CACHE_ONLY:
        raise Pending(path)
    t0 = time.time()
    d = spice.run_ctl(txt, VECS, corner=corner, temp=temp, vdd=vdd, timeout=timeout)
    rt = time.time() - t0
    t = d["time"]
    tk = np.arange(n) * T
    v = {k: np.interp(tk, t, d[k]) for k in VECS}
    out = dict(bits=(v["v(bit)"] > vdd / 2).astype(np.int8),
               x1=v["v(xm.o1p)"] - v["v(xm.o1n)"], x2=v["v(xm.o2p)"] - v["v(xm.o2n)"],
               cm1=0.5 * (v["v(xm.o1p)"] + v["v(xm.o1n)"]),
               cm2=0.5 * (v["v(xm.o2p)"] + v["v(xm.o2n)"]), vcm=v["v(vcm)"],
               runtime_s=np.float64(rt))
    if cache:
        os.makedirs(CACHE_DIR, exist_ok=True)
        np.savez_compressed(path + ".tmp.npz", **out)
        os.replace(path + ".tmp.npz", path)
    return {**out, "runtime_s": rt, "cached": False}


def simulate(vin_fn, n_bits: int, corner: str = "typical", temp: float = 27,
             clocks: str = "ideal", **kw) -> np.ndarray:
    """Bitstream (int8 0/1, length n_bits) as codec_core samples it (mod_clk falling edge)."""
    return simulate_full(vin_fn, n_bits, corner, temp, clocks, **kw)["bits"]


def pcm(bits, lead: int = N_LEAD) -> np.ndarray:
    """model.decimator.decimate of the bits, the first `lead` output samples dropped."""
    n = len(bits) // 128 * 128
    return decimate(np.asarray(bits[:n], dtype=np.int64))[lead:]


def sndr(bits, n_out: int = N_OUT, lead: int = N_LEAD) -> float:
    """SNDR [dB] over loop.band_lo/hi_hz of the decimated bits (model.analysis),
    on the last n_out output samples (coherent tone f0(n_out))."""
    x = pcm(bits, lead)[-n_out:]
    # short records: snr_db_pcm's signal window would swallow the 2nd and 3rd harmonic
    if n_out < 1024:
        return sinad_db_coherent(x, f0(n_out), FS_OUT, BAND)
    return snr_db_pcm(x, f0(n_out), FS_OUT, BAND)


def amp_v(dbfs: float) -> float:
    return FS_V * 10 ** (dbfs / 20)
