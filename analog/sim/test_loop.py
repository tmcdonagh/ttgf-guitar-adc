# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""Transistor-level modulator loop through the real decimator (Plan 2 Task 8).

    .venv/bin/pytest analog/sim/test_loop.py -q -m "not slow"   (structure, seconds)
    .venv/bin/pytest analog/sim/test_loop.py -q                 (everything: many hours)
    .venv/bin/python analog/sim/test_loop.py      -> analog/results/loop.txt, loop_psd.png

Testbench: analog/sim/loop_tb.py (real bias, real refs with the R8 VCM pad network, codec
flop model, kT/C as a trnoise source on vinp). SNDR: loop_tb.sndr = model.decimator.decimate
-> model.analysis.snr_db_pcm over loop.band_lo/hi_hz on the last n_out output samples after
N_LEAD = 32 samples of settling, tone loop_tb.f0(n_out) coherent in the record. Record lengths
(ruling R20, specs.yaml loop.rec_*): typical 1024, corners / CM offset / idle / reltol check
256, clkgen-vs-ideal 128 (noise off). Corner grid (R20): 5 corners at 27 C + ss / ff at -40 /
125 C.

All-in SNR (ruling R15). The transient simulates kT/C only; OTA1's noise is added in
quadrature, referred to the modulator input by the noise gain g = (Cs1 + Cdac1 + Cp)/Cs1
(docs/analog-arch.md noise budget, model.study.arch_noise_params):
- in-band (incl. 1/f): g x the measured OTA1 input-referred noise of that corner / temp
  (analog/results/ota1.txt, Task 6: 8.79 uV at typical 27 C);
- sampled thermal (folds into the band): two sides x g^2 (8/3) kT beta / CL, the in-band
  share (2 x band / fs) of it (arch_noise_params' formula).
`allin_r15_literal` (the measured OTA noise without g, nothing folded) is reported too.

Limits (analog/specs.yaml): loop.sndr_db_typ_min, loop.sndr_db_corner_min,
loop.clkgen_delta_db_max, loop.cm_offset_mv / loop.cm_offset_db_max, loop.idle_tone_dbfs_max,
loop.overload_in_dbfs, loop.recovery_us_max, loop.recovery_mean_max, ota1.swing_vpk_diff,
cmfb.cm_err_mv_max.
"""
import functools
import math
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ANALOG = os.path.dirname(HERE)
REPO = os.path.dirname(ANALOG)
sys.path[:0] = [HERE, ANALOG, os.path.join(ANALOG, "blocks"), REPO]

import specs  # noqa: E402
import loop_tb as L  # noqa: E402
import modulator  # noqa: E402
from spice import CORNERS  # noqa: E402

S = specs.load()
JOBS = 2                                  # repo rule: <= 2 heavy jobs
AMP = L.amp_v(-6.0)
N_TYP = int(S["loop.rec_typ_samples"])    # R20 record lengths (specs.yaml comment)
N_SHORT = int(S["loop.rec_short_samples"])
N_CLK = int(S["loop.rec_clkgen_samples"])
# R20: 9 corner points (all corners at 27 C, ss / ff also at -40 / 125 C), ideal phases
GRID = tuple([(c, 27) for c in CORNERS] + [(c, t) for c in ("ss", "ff") for t in (-40, 125)])
slow = pytest.mark.slow


def tone(n_out):
    return L.Tone(AMP, L.f0(n_out))


def _jobs():
    """JOBS, or 1 while the loop campaign (analog/sim/loop_campaign.py) is alive: it holds
    one simulation slot, and the repo rule is <= 2 heavy jobs in total."""
    try:
        pid = int(open(os.path.join(L.CACHE_DIR, "campaign.pid")).read())
        if os.path.exists(f"/proc/{pid}"):
            return 1
    except (OSError, ValueError):
        pass
    return JOBS


def _pmap(fn, pts):
    with ThreadPoolExecutor(max_workers=_jobs()) as ex:
        return list(ex.map(fn, pts))


# ---------------------------------------------------------------- runs (cached on disk)
@functools.cache
def tone_run(n_out, corner="typical", temp=27, clocks="ideal", cm_v=0.0, noise=True,
             reltol=None):
    return L.simulate_full(tone(n_out), L.n_bits(n_out), corner, temp, clocks, cm_v=cm_v,
                           noise=noise, reltol=reltol or L.RELTOL)


@functools.cache
def corner_grid():
    return dict(zip(GRID, _pmap(lambda p: tone_run(N_SHORT, *p), GRID)))


@functools.cache
def idle_run():
    return L.simulate_full(L.Steps(((0.0, 0.0),)), L.n_bits(N_SHORT), "typical", 27, "ideal")


T_REL = 20e-6                             # release of the rail force / end of the overload
N_REC = int((T_REL + 4 * S["loop.recovery_us_max"] * 1e-6) * L.FS_MOD)


@functools.cache
def rail_run(mode):
    """mode "diff": o1p, o2p at VDD and o1n, o2n at 0 V; "cm": all four OTA outputs at VDD."""
    vdd = 3.3
    nodes = ({"o1p": vdd, "o1n": 0.0, "o2p": vdd, "o2n": 0.0} if mode == "diff"
             else {"o1p": vdd, "o1n": vdd, "o2p": vdd, "o2n": vdd})
    return L.simulate_full(L.Steps(((0.0, 0.0),)), N_REC, "typical", 27, "ideal",
                           force=(T_REL, nodes))


@functools.cache
def overload_run():
    u = L.amp_v(S["loop.overload_in_dbfs"])
    return L.simulate_full(L.Steps(((0.0, u), (T_REL, 0.0))), N_REC, "typical", 27, "ideal")


# ---------------------------------------------------------------- noise (R15)
def ota1_noise_uv(corner, temp, path=os.path.join(ANALOG, "results", "ota1.txt")):
    """Measured OTA1 input-referred in-band noise [uV rms] (Task 6 results table)."""
    for ln in open(path):
        f = ln.split()
        if len(f) > 11 and f[0] == corner and re.fullmatch(r"-?\d+", f[1]) \
                and int(f[1]) == temp:
            return float(f[11])
    raise KeyError((corner, temp))


def noise_gain():
    return (S["loop.cs_ff"] + S["loop.cdac_ff"] + S["loop.cp_ff"]) / S["loop.cs_ff"]


def ota1_folded_v(temp):
    """OTA1 sampled thermal noise in band [V rms] (model.study.arch_noise_params)."""
    f = 1e-15
    cs, cd, cp, ci = (S[k] * f for k in ("loop.cs_ff", "loop.cdac_ff", "loop.cp_ff",
                                          "loop.ci_ff"))
    cl = (ci * (cs + cd + cp) / (ci + cs + cd + cp)
          + (S["loop.cs2_ff"] + S["loop.cdac2_ff"] + S["cmfb.cc_ff"]
             + S["probebuf.cin_on_ff_max"]) * f + cp / 2)
    beta, g = ci / (ci + cs + cd + cp), noise_gain()
    s_w = 2 * g * g * (8 / 3) * L.K_B * (temp + 273.15) * beta / cl / (L.FS_MOD / 2)
    return math.sqrt(s_w * (L.BAND[1] - L.BAND[0]))


def combine(sndr_db, *noise_v):
    """Add noise voltages (rms, input-referred) in quadrature to a measured SNDR."""
    sig = AMP / math.sqrt(2)
    n2 = (sig / 10 ** (sndr_db / 20)) ** 2 + sum(v * v for v in noise_v)
    return 20 * math.log10(sig / math.sqrt(n2))


def allin(sndr_db, corner, temp):
    ct = noise_gain() * ota1_noise_uv(corner, temp) * 1e-6
    return combine(sndr_db, ct, ota1_folded_v(temp))


def allin_r15_literal(sndr_db, corner, temp):
    return combine(sndr_db, ota1_noise_uv(corner, temp) * 1e-6)


# ---------------------------------------------------------------- recovery metric
def recovery_us(r):
    """Time after T_REL until, for the rest of the run: |x1|, |x2| <= ota1.swing_vpk_diff and
    both output CMs within cmfb.cm_err_mv_max of VCM. Every 128-bit window (one output sample)
    that starts after that must have |mean(2 bit - 1)| <= loop.recovery_mean_max (input is 0),
    else inf: a window reaching back before the recovery would only measure its own length."""
    b = 2.0 * r["bits"] - 1
    sw, cm = S["ota1.swing_vpk_diff"], S["cmfb.cm_err_mv_max"] * 1e-3
    ok = ((np.abs(r["x1"]) <= sw) & (np.abs(r["x2"]) <= sw)
          & (np.abs(r["cm1"] - r["vcm"]) <= cm) & (np.abs(r["cm2"] - r["vcm"]) <= cm))
    k0 = int(math.ceil(T_REL * L.FS_MOD))
    bad = np.nonzero(~ok[k0:])[0]
    k1 = k0 + (int(bad[-1]) + 1 if len(bad) else 0)
    if len(b) - k1 < 128:
        return math.inf                                      # never recovered
    means = np.convolve(b[k1:], np.ones(128) / 128, mode="valid")
    if np.abs(means).max() > S["loop.recovery_mean_max"]:
        return math.inf                                      # analog state fine, bits wrong
    return (k1 - k0) / L.FS_MOD * 1e6


def idle_tone_dbfs(bits):
    """Largest single in-band bin of the decimated idle output [dBFS, sine of 32768]."""
    from scipy.signal.windows import blackmanharris
    x = L.pcm(bits)[-N_SHORT:].astype(float)
    x -= x.mean()
    w = blackmanharris(len(x), sym=False)
    X = np.abs(np.fft.rfft(x * w)) / (np.sum(w) / 2) / 32768
    f = np.arange(len(X)) * L.FS_OUT / len(x)
    m = (f >= L.BAND[0]) & (f <= L.BAND[1])
    return float(20 * np.log10(X[m].max() + 1e-30))


# ---------------------------------------------------------------- paired-run metrics (R25)
def swing_stats(r, lead=64):
    """(max |x1|, mean x1, max |x2|, mean x2) [V diff] over the stored points after lead."""
    x1, x2 = r["x1"][lead:], r["x2"][lead:]
    return (float(np.abs(x1).max()), float(x1.mean()), float(np.abs(x2).max()),
            float(x2.mean()))


def pair_agrees(a, b):
    """R25 co-metric: integrator peak swing within loop.pair_peak_tol_v and mean within
    loop.pair_mean_tol_v, for x1 and x2 (from the cached x1 / x2 at every stored point)."""
    sa, sb = swing_stats(a), swing_stats(b)
    tol = (S["loop.pair_peak_tol_v"], S["loop.pair_mean_tol_v"]) * 2
    return all(abs(p - q) <= t for p, q, t in zip(sa, sb, tol))


def sigma_diff_twin(n_out, noise, seeds=range(16)):
    """sigma [dB] of the difference of two independent SNDR estimates (sqrt 2 x the per-run
    std) of the behavioural twin at n_out samples. noise=True: kT/C (arch_noise_params,
    ota=False); False: noiseless loop with a 1 nF kT/C dither (in-band ~0.2 uV, far below
    the quantization noise) so that the seeds are independent realizations."""
    from model import study
    from model.adc_behav import NoiseParams, adc_modulate
    p = (study.arch_noise_params(S, ota=False) if noise else
         NoiseParams(swing=S["loop.fs_vpk_diff"], v_clip=S["ota1.swing_vpk_diff"],
                     c_samp=1e-9))
    t = np.arange(L.n_bits(n_out)) / L.FS_MOD
    x = AMP * np.sin(2 * np.pi * L.f0(n_out) * t)
    v = [L.sndr(adc_modulate(x, p, seed=k), n_out) for k in seeds]
    return float(np.std(v, ddof=1) * math.sqrt(2))


# ---------------------------------------------------------------- fast tests
def test_sigma_diff_specs():
    """The R25 sigma_diff values in specs.yaml are the twin's (16 seeds), to 0.1 dB."""
    assert sigma_diff_twin(N_CLK, False) == pytest.approx(S["loop.clkgen_sigma_diff_db"],
                                                          abs=0.1)
    assert sigma_diff_twin(N_SHORT, True) == pytest.approx(S["loop.cm_sigma_diff_db"],
                                                           abs=0.1)


def test_pair_agrees_metric():
    r = dict(x1=np.full(100, 0.5), x2=np.full(100, 0.2))
    assert pair_agrees(r, dict(x1=r["x1"] + 0.004, x2=r["x2"]))
    assert not pair_agrees(r, dict(x1=r["x1"] * 1.2, x2=r["x2"]))
def test_dsm_ports():
    for clocks, extra in (("clkgen", ()), ("ideal", modulator.PHASE_PORTS)):
        txt = modulator.netlist(clocks)
        sub = [ln for ln in txt.splitlines() if ln.startswith(".subckt dsm ")]
        assert len(sub) == 1
        ports = sub[0].split()[2:]
        assert tuple(ports[:10]) == ("vdd", "vss", "vinp", "vinn", "vrefp", "vcm", "vrefn",
                                     "mod_clk", "bit", "ibias")
        assert tuple(ports) == modulator.PORTS + extra
    assert "XG vdd vss mod_clk" in modulator.netlist("clkgen")
    assert "clkgen\n" not in modulator.netlist("ideal").split(".subckt dsm")[1]


def test_loop_caps_from_specs():
    c = modulator.caps_ff()
    assert c["cs1"] / c["ci1"] == 0.25 and c["cs2"] / c["ci2"] == 0.25
    spread = S["loop.vrefp_v"] - S["loop.vrefn_v"]
    assert c["cd1"] * spread == pytest.approx(c["cs1"] * S["loop.fs_vpk_diff"])
    assert c["cd2"] * spread * 8 == pytest.approx(c["ci2"] * S["loop.fs_vpk_diff"])


def test_ktc_level():
    """kT/C source: 16.8 uV in band at 27 C (docs/analog-arch.md noise budget)."""
    inband = L.ktc_sigma_v(27) * math.sqrt(2 * (L.BAND[1] - L.BAND[0]) / L.FS_MOD)
    assert inband == pytest.approx(16.8e-6, rel=0.03)


def test_sndr_helper_on_behavioural_bits():
    """loop_tb.sndr on the behavioural model (ideal, noiseless) at the same record and tone:
    the 90.8 dB noiseless ceiling class (docs/study.md)."""
    from model.adc_behav import NoiseParams, adc_modulate
    t = np.arange(L.n_bits()) / L.FS_MOD
    bits = adc_modulate(AMP * np.sin(2 * np.pi * L.f0() * t),
                        NoiseParams(swing=S["loop.fs_vpk_diff"], v_clip=S["ota1.swing_vpk_diff"]))
    assert 88.0 <= L.sndr(bits) <= 94.0


def test_deck_has_the_r8_vcm_network():
    d = L.deck(tone(N_SHORT), 256)
    assert "Xr vdd 0 vrefp vcm vrefn vcm_pad refs" in d
    assert f"Rpath vcm_pad padx {S['refs.pad_path_r_ohm']}" in d
    assert f"Cext padx 0 {S['refs.vcm_ext_uf_min']}u" in d
    assert "trnoise(" in d


# ---------------------------------------------------------------- loop tests (slow)
@slow
def test_reltol_choice():
    """R20: loop_tb.RELTOL = 1e-3 is valid only if a typical N_SHORT record agrees with
    reltol 1e-4 within loop.reltol_delta_db_max."""
    a = L.sndr(tone_run(N_SHORT, reltol=1e-4)["bits"], N_SHORT)
    b = L.sndr(tone_run(N_SHORT, reltol=1e-3)["bits"], N_SHORT)
    assert L.RELTOL == 1e-4 or abs(a - b) <= S["loop.reltol_delta_db_max"], (a, b)


@slow
def test_sndr_typical():
    """-6 dBFS, typical 27 C, ideal phases, kT/C on, VCM from the real refs path, N_TYP."""
    s = L.sndr(tone_run(N_TYP)["bits"], N_TYP)
    assert s >= S["loop.sndr_db_typ_min"], s
    a = allin(s, "typical", 27)
    assert a >= S["loop.sndr_db_typ_min"], (s, a)


@slow
def test_sndr_corners():
    res = {p: L.sndr(r["bits"], N_SHORT) for p, r in corner_grid().items()}
    bad = {p: v for p, v in res.items() if v < S["loop.sndr_db_corner_min"]}
    assert not bad, bad
    bad = {p: allin(v, *p) for p, v in res.items()
           if allin(v, *p) < S["loop.sndr_db_corner_min"]}
    assert not bad, bad


@slow
def test_sndr_clkgen():
    """Real clkgen vs ideal phases, typical, identical stimulus, noise off. Not deterministic:
    other clock edges give another bitstream, i.e. another realization of the shaped
    quantization noise. R25: |delta| <= loop.clkgen_delta_db_max + 2 loop.clkgen_sigma_diff_db,
    and the integrator swing co-metric (pair_agrees) must hold."""
    a, b = tone_run(N_CLK, clocks="clkgen", noise=False), tone_run(N_CLK, noise=False)
    d = L.sndr(a["bits"], N_CLK) - L.sndr(b["bits"], N_CLK)
    assert abs(d) <= S["loop.clkgen_delta_db_max"] + 2 * S["loop.clkgen_sigma_diff_db"], d
    assert pair_agrees(a, b), (swing_stats(a), swing_stats(b))


def test_recovery_metric():
    """recovery_us on made-up records: it times the analog state, and still rejects bad bits."""
    n, k0 = N_REC, int(math.ceil(T_REL * L.FS_MOD))
    z = np.zeros(n)
    good = dict(bits=np.arange(n) % 2, x1=z.copy(), x2=z, cm1=z, cm2=z, vcm=z)
    assert recovery_us(good) == 0
    late = {**good, "x1": np.where(np.arange(n) < k0 + 40, 9.0, 0.0)}
    assert recovery_us(late) == pytest.approx(40 / L.FS_MOD * 1e6)
    assert recovery_us({**good, "x1": z + 9.0}) == math.inf
    stuck = good["bits"].copy()
    stuck[k0 + 200:k0 + 300] = 1                             # wrong output after the recovery
    assert recovery_us({**good, "bits": stuck}) == math.inf


@slow
def test_loop_recovers_from_rail():
    for mode in ("diff", "cm"):
        t = recovery_us(rail_run(mode))
        assert t <= S["loop.recovery_us_max"], (mode, t)


@slow
def test_overload_recovery():
    r = overload_run()
    k = int(T_REL * L.FS_MOD)
    assert np.mean(r["bits"][k // 2:k]) > 0.95          # it was overloaded (all +FS)
    t = recovery_us(r)
    assert t <= S["loop.recovery_us_max"], t


@slow
def test_input_cm_offset():
    """R25: |SNDR(cm) - SNDR(0)| <= loop.cm_offset_db_max + 2 loop.cm_sigma_diff_db (the
    256-sample estimates scatter by ~1 dB each), plus the swing co-metric."""
    r0 = tone_run(N_SHORT)
    base = L.sndr(r0["bits"], N_SHORT)
    cm = S["loop.cm_offset_mv"] * 1e-3
    lim = S["loop.cm_offset_db_max"] + 2 * S["loop.cm_sigma_diff_db"]
    for v in (cm, -cm):
        r = tone_run(N_SHORT, cm_v=v)
        s = L.sndr(r["bits"], N_SHORT)
        assert abs(base - s) <= lim, (v, base, s)
        assert pair_agrees(r0, r), (v, swing_stats(r0), swing_stats(r))


@slow
def test_idle_tones_transistor():
    t = idle_tone_dbfs(idle_run()["bits"])
    assert t <= S["loop.idle_tone_dbfs_max"], t


# ---------------------------------------------------------------- results
def model_refs(n_out=None, seeds=range(8)):
    """Behavioural predictions: the study point (docs/study.md: 500 fF, m = 4, shared cap,
    4800 samples, 3 seeds), the architecture model (model.study.arch_noise_params, kT/C only
    and + OTA1 at spec), and the kT/C-only behavioural twin on THIS record (n_out, f0) as
    the mean SNDR over `seeds` (noise powers averaged)."""
    from model import study
    from model.adc_behav import adc_modulate
    from model.analysis import snr_db_pcm
    from model.decimator import decimate
    out = dict(study=study.measure(study.Design(500e-15, 4).noise_params())[0],
               arch_ktc=study.measure(study.arch_noise_params(S, ota=False))[0],
               arch_ota=study.measure(study.arch_noise_params(S, ota=True))[0])
    if n_out:
        p = study.arch_noise_params(S, ota=False)
        t = np.arange(L.n_bits(n_out)) / L.FS_MOD
        x = AMP * np.sin(2 * np.pi * L.f0(n_out) * t)
        v = [snr_db_pcm(decimate(adc_modulate(x, p, seed=k))[L.N_LEAD:][-n_out:],
                        L.f0(n_out), L.FS_OUT, L.BAND) for k in seeds]
        out["twin"] = float(-10 * np.log10(np.mean(10 ** (-np.asarray(v) / 10))))
        out["twin_std"] = float(np.std(v))
    return out


def _swing(r):
    return (f"|x1| {np.abs(r['x1'][64:]).max():.2f} |x2| {np.abs(r['x2'][64:]).max():.2f} V, "
            f"CM1-VCM {1e3 * np.abs(r['cm1'][64:] - r['vcm'][64:]).max():.1f} "
            f"CM2-VCM {1e3 * np.abs(r['cm2'][64:] - r['vcm'][64:]).max():.1f} mV")


def _get(fn, *a, **k):
    """Cached run or None (PENDING) while loop_tb.CACHE_ONLY is set."""
    try:
        return fn(*a, **k)
    except L.Pending:
        return None


PEND = "PENDING"


def write_results(path=os.path.join(ANALOG, "results", "loop.txt"),
                  png=os.path.join(ANALOG, "results", "loop_psd.png"), simulate=False):
    """loop.txt / loop_psd.png from the disk-cached runs. simulate=False (default): runs not
    in .cache/loop/ yet are reported as PENDING (the campaign fills them in)."""
    old, L.CACHE_ONLY = L.CACHE_ONLY, not simulate
    try:
        _write_results(path, png)
    finally:
        L.CACHE_ONLY = old


def _write_results(path, png):
    h = lambda r: f"{r['runtime_s'] / 3600:.2f} h"
    sn = lambda r, n: L.sndr(r["bits"], n)
    m = model_refs(N_TYP)
    Lr = ["# Transistor-level modulator loop (analog/blocks/modulator.py, analog/sim/loop_tb.py),"
          " Plan 2 Task 8. Generated by analog/sim/test_loop.py (PENDING = run not in the "
          "cache yet; analog/sim/loop_campaign.py fills it)",
          f"# -6 dBFS ({AMP:.3f} V pk diff), kT/C on (trnoise), real bias + refs (R8 VCM "
          f"network), ideal phases at the R16 maxima unless noted; reltol {L.RELTOL:g} (R23)",
          f"# records (R20): typical {N_TYP}, corners / CM / idle {N_SHORT}, clkgen {N_CLK} "
          f"output samples (+{L.N_LEAD} lead); SNDR 1-sigma scatter (behavioural twin): "
          "0.3 dB at 1024, 0.9 dB at 256, 1.3 dB at 128 (8 seeds; 16 seeds give ~1.1 at 256 and "
          "128); paired-delta sigma_diff (R25, 16 seeds): "
          f"clkgen {S['loop.clkgen_sigma_diff_db']} dB, CM {S['loop.cm_sigma_diff_db']} dB",
          f"# all-in (R15/R22, binding, CONSERVATIVE): SNDR + g x OTA1 measured in-band noise "
          f"(g = {noise_gain():.2f}) + folded OTA1 thermal ({ota1_folded_v(27) * 1e6:.1f} uV at "
          "27 C); conservative because g = (Cs + Cdac + Cp)/Cs overstates the true LF noise gain"
          " (~1.75) and the folded share double-counts the baseband white noise; literal R15: "
          "SNDR + OTA1 measured noise only",
          f"# model references: study point (500 fF, m=4) {m['study']:.2f} dB; architecture "
          f"model kT/C only {m['arch_ktc']:.2f}, + OTA1 at spec {m['arch_ota']:.2f}; kT/C-only "
          f"twin on the {N_TYP} record {m['twin']:.2f} dB (seed std {m['twin_std']:.2f})",
          "", "## typical 27 C"]
    typ = _get(tone_run, N_TYP)
    s_typ = a_typ = None
    if typ is None:
        Lr.append(f"SNDR {PEND} ({N_TYP} samples)")
    else:
        s_typ = sn(typ, N_TYP)
        a_typ = allin(s_typ, "typical", 27)
        Lr += [f"SNDR {s_typ:.2f} dB  (f0 {L.f0(N_TYP):.1f} Hz, {N_TYP} samples, runtime {h(typ)})",
               f"all-in {a_typ:.2f} dB (binding, conservative), literal R15 "
               f"{allin_r15_literal(s_typ, 'typical', 27):.2f} dB (limit "
               f"{S['loop.sndr_db_typ_min']:.0f})",
               f"swing: {_swing(typ)}",
               f"all-in - study = {a_typ - m['study']:+.2f} dB (checkpoint: miss > 3 dB); "
               f"transistor - twin = {s_typ - m['twin']:+.2f} dB"]
    Lr += ["", f"## corners ({N_SHORT} samples, ideal phases; R20 9-point grid)",
           "# corner   T[C]  SNDR[dB]  OTA1[uV]  all-in(cons.)[dB]  literal[dB]  runtime  swing"]
    for c, t in GRID:
        r = _get(tone_run, N_SHORT, c, t)
        if r is None:
            Lr.append(f"{c:<8} {t:>5}  {PEND}")
            continue
        v = sn(r, N_SHORT)
        Lr.append(f"{c:<8} {t:>5}  {v:8.2f}  {ota1_noise_uv(c, t):8.2f}  {allin(v, c, t):10.2f}  "
                  f"{allin_r15_literal(v, c, t):11.2f}  {h(r):>7}  {_swing(r)}")
    ra, rb = _get(tone_run, N_SHORT, reltol=1e-4), _get(tone_run, N_SHORT, reltol=1e-3)
    Lr += ["", f"## reltol check (R20.1, typical, {N_SHORT} samples; limit +-"
           f"{S['loop.reltol_delta_db_max']} dB)"]
    Lr.append(PEND if ra is None or rb is None else
              f"1e-4 {sn(ra, N_SHORT):.2f} dB ({h(ra)}), 1e-3 {sn(rb, N_SHORT):.2f} dB ({h(rb)}):"
              f" delta {sn(rb, N_SHORT) - sn(ra, N_SHORT):+.2f} dB -> reltol {L.RELTOL:g}")
    ck = _get(tone_run, N_CLK, clocks="clkgen", noise=False)
    ci = _get(tone_run, N_CLK, noise=False)
    Lr += ["", f"## clkgen vs ideal phases (typical, {N_CLK} samples, noise off; R25 limit "
           f"+-({S['loop.clkgen_delta_db_max']} + 2 x sigma_diff {S['loop.clkgen_sigma_diff_db']})"
           " dB; not deterministic: other clock edges = another quantization-noise realization)"]
    Lr.append(f"clkgen {PEND if ck is None else f'{sn(ck, N_CLK):.2f} dB ({h(ck)})'}, ideal "
              f"{PEND if ci is None else f'{sn(ci, N_CLK):.2f} dB ({h(ci)})'}"
              + ("" if ck is None or ci is None else
                 f", delta {sn(ck, N_CLK) - sn(ci, N_CLK):+.2f} dB; swing co-metric "
                 f"{'PASS' if pair_agrees(ck, ci) else 'FAIL'} (clkgen "
                 + "/".join(f"{v:.3f}" for v in swing_stats(ck)) + ", ideal "
                 + "/".join(f"{v:.3f}" for v in swing_stats(ci))
                 + " V: max|x1|/mean x1/max|x2|/mean x2)"))
    cmv = S["loop.cm_offset_mv"] * 1e-3
    Lr += ["", f"## input CM offset (typical, {N_SHORT} samples; R25 limit +-("
           f"{S['loop.cm_offset_db_max']} + 2 x sigma_diff {S['loop.cm_sigma_diff_db']}) dB)"]
    base = None if ra is None else sn(ra, N_SHORT)
    for v in (cmv, -cmv):
        r = _get(tone_run, N_SHORT, cm_v=v)
        Lr.append(f"{v * 1e3:+.0f} mV: " + (PEND if r is None or base is None else
                  f"{sn(r, N_SHORT):.2f} dB vs base {base:.2f} (cost "
                  f"{base - sn(r, N_SHORT):+.2f} dB, {h(r)}); swing co-metric "
                  f"{'PASS' if pair_agrees(ra, r) else 'FAIL'}"))
    idle = _get(idle_run)
    Lr += ["", f"## idle (zero input, typical, {N_SHORT} samples; limit "
           f"{S['loop.idle_tone_dbfs_max']:.0f} dBFS)",
           PEND if idle is None else
           f"largest in-band bin {idle_tone_dbfs(idle['bits']):.1f} dBFS, bit mean "
           f"{idle['bits'][64 * 128:].mean():.4f} ({h(idle)})",
           "", f"## recovery (release at {T_REL * 1e6:.0f} us; limit "
           f"{S['loop.recovery_us_max']:.0f} us)"]
    for k, fn, a in (("rail diff", rail_run, ("diff",)), ("rail cm", rail_run, ("cm",)),
                     ("overload", overload_run, ())):
        r = _get(fn, *a)
        Lr.append(f"{k}: " + (PEND if r is None else f"{recovery_us(r):.2f} us ({h(r)})"))
    Lr += ["", "# note: analog/results/ota1.txt's half-bias column is still the Task 6 -50 % "
           "run; the R21 -45 % re-run (worst 64.41 ns <= 67.8) is in the Task 8 report "
           "(regeneration deferred, R23)"]
    open(path, "w").write("\n".join(Lr) + "\n")
    print("\n".join(Lr))
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from scipy.signal.windows import blackmanharris
    fig, ax = plt.subplots(figsize=(9, 4.5))
    curves = [(lab, r, n) for lab, r, n in (("-6 dBFS typical", typ, N_TYP),
                                             ("idle", idle, N_SHORT)) if r is not None]
    for lab, r, n in curves:
        x = L.pcm(r["bits"])[-n:].astype(float) / 32768
        x -= x.mean()
        wn = blackmanharris(n, sym=False)
        X = np.abs(np.fft.rfft(x * wn)) / (np.sum(wn) / 2)
        f = np.arange(len(X)) * L.FS_OUT / n
        ax.semilogx(f[1:], 20 * np.log10(X[1:] + 1e-12), lw=0.8, label=lab)
    ax.axvline(L.BAND[1], color="k", ls=":")
    ax.set(xlabel="f [Hz]", ylabel="dBFS (sine)", ylim=(-160, 0),
           title="Transistor loop through the decimator" + (
               f": SNDR {s_typ:.1f} dB, all-in {a_typ:.1f} dB" if s_typ else " (PENDING)"))
    if curves:
        ax.legend()
    fig.tight_layout()
    fig.savefig(png, dpi=120)


if __name__ == "__main__":
    write_results()
