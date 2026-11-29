# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""Reference ladder tests (Plan 2 Task 5). Limits: analog/specs.yaml refs.*, loop.*.

    .venv/bin/pytest analog/blocks/test_refs.py -q        (~3-4 min)
    .venv/bin/python analog/blocks/test_refs.py           -> analog/results/refs.txt

Kick testbench (separate-Cdac scheme, docs/analog-arch.md (b), model/ref_loading.py): one
DAC cap per side, refs.kick_ff (Cdac1 + Cdac2) x (1 +- refs.kick_mismatch_pct/2 %), top plate
on the virtual ground (an ideal VDD/2 source: only the bottom plate's charge matters). phi1:
both bottom plates on the internal VCM (reset). phi2: bit 1 -> P side on VREFP, N side on
VREFN; bit 0 -> the other way round. Ideal switches, Ron = switches.rc_ns_max /
(loop.cs_ff + loop.cdac_ff) (the TG spec), non-overlap clockgen.nonoverlap_ns_max (the
shortest phi2), mod_clk loop.fs_hz. The loop's sampling edge is the end of phi2: the Cdac
charge is set by the reference voltage when its switch opens. ua[2] carries
refs.vcm_ext_uf_min to ground (the internal 500 ohm is inside the block).
Corners: MOS corner + matched resistor corner (spice.RES_CORNER).
"""
import os
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ANALOG = os.path.dirname(HERE)
sys.path[:0] = [HERE, ANALOG, os.path.join(ANALOG, "sim")]

import specs  # noqa: E402
from spice import CORNERS, run  # noqa: E402
import refs  # noqa: E402

S = specs.load()
TEMPS = (-40, 27, 125)
JOBS = 2
PORTS = ("vdd", "vss", "vrefp", "vcm", "vrefn", "vcm_pad")
T_CLK = 1 / S["loop.fs_hz"]
T_HALF = T_CLK / 2
T_NO = S["clockgen.nonoverlap_ns_max"] * 1e-9
T_EDGE = 0.2e-9
RON = S["switches.rc_ns_max"] * 1e-9 / ((S["loop.cs_ff"] + S["loop.cdac_ff"]) * 1e-15)
SPREAD = S["loop.vrefp_v"] - S["loop.vrefn_v"]
# 16-bit LSB of the input full scale (2 FS / 2^16) seen in the VREFP - VREFN domain:
# a spread error d gives an input-referred error d * FS / spread (Cdac * spread = Cs * FS)
LSB_SPREAD_V = 2 * SPREAD / 2 ** 16
N_WARM = 24                    # cycles before measuring (diff-mode tau ~ 65 ns)


def _pmap(fn, pts):
    with ThreadPoolExecutor(max_workers=JOBS) as ex:
        return list(ex.map(fn, pts))


def bits_for(n, seed=5):
    return np.random.default_rng(seed).integers(0, 2, n)


def _pwl_bits(bits):
    """Bit k is valid from mid-phi1 of cycle k-1 to mid-phi1 of cycle k (phi2 of cycle k
    is [k T + T_NO, k T + T_HALF])."""
    pts = [(0.0, bits[0])]
    for k in range(1, len(bits)):
        t = k * T_CLK - T_HALF / 2
        pts += [(t, bits[k - 1]), (t + T_EDGE, bits[k])]
    body = [f"{t:.6e} {v}" for t, v in pts]
    return "pwl(" + "\n+ ".join(" ".join(body[i:i + 8]) for i in range(0, len(body), 8)) + ")"


def kick_tb(bits, scheme="separate", ext=True):
    """refs + the Cdac kick load. scheme "onesided" (negative control): a 0 bit leaves both
    caps parked on VCM in phi2, so the reference load depends on the bit."""
    c = S["refs.kick_ff"] * 1e-15
    m = S["refs.kick_mismatch_pct"] / 100
    n = len(bits)
    ph2 = f"pulse(0 1 {T_NO:.6e} {T_EDGE} {T_EDGE} {T_HALF - T_NO - T_EDGE:.6e} {T_CLK:.6e})"
    ph1 = (f"pulse(0 1 {T_HALF + T_NO:.6e} {T_EDGE} {T_EDGE} "
           f"{T_HALF - T_NO - T_EDGE:.6e} {T_CLK:.6e})")
    cpn = "v(ph2)*(1-v(bit))" if scheme == "separate" else "0"
    lines = [refs.netlist(), "Vdd vdd 0 {vdd}",
             "Xr vdd 0 vrefp vcm vrefn pad refs",
             f"Cext pad 0 {S['refs.vcm_ext_uf_min']}u" if ext else "",
             ".model swm sw vt=0.5 vh=0.1 ron=%g roff=1e13" % RON,
             "Vtop top 0 {vdd/2}",
             f"Ckp top bp {c * (1 + m / 2):.6e}",
             f"Ckn top bn {c * (1 - m / 2):.6e}",
             f"Vph1 ph1 0 {ph1}", f"Vph2 ph2 0 {ph2}", f"Vbit bit 0 {_pwl_bits(bits)}",
             "Bcpp cpp 0 v=v(ph2)*v(bit)", f"Bcpn cpn 0 v={cpn}",
             "S1p bp vcm ph1 0 swm", "S1n bn vcm ph1 0 swm",
             "S2pp bp vrefp cpp 0 swm", "S2nn bn vrefn cpp 0 swm",
             "S2pn bp vrefn cpn 0 swm", "S2np bn vrefp cpn 0 swm",
             ".options reltol=1e-5 vntol=1e-8 abstol=1e-15 method=gear",
             f".tran 0.05n {n * T_CLK:.6e} 0 0.25n",
             ".save v(vrefp) v(vrefn) v(vcm) v(pad)"]
    return "\n".join(l for l in lines if l) + "\n"


def sample_edges(d, n):
    """VREFP, VCM, VREFN just before each phi2 switch opens (the loop's sampling edge)."""
    t = d["time"]
    ts = np.arange(n) * T_CLK + T_HALF - 0.5e-9
    return {k: np.interp(ts, t, d[f"v({k})"]) for k in ("vrefp", "vcm", "vrefn")}


def bit_dependence(e, bits, lags=4):
    """max over lag j of |mean(e_k | b_(k-j) = 1) - mean(e_k | b_(k-j) = 0)|, k >= N_WARM."""
    out = []
    for j in range(lags):
        k = np.arange(max(N_WARM, j), len(e))
        b = bits[k - j]
        out.append(abs(e[k][b == 1].mean() - e[k][b == 0].mean()))
    return max(out), out


def kick_point(corner, temp, n, scheme="separate", vdd=3.3):
    bits = bits_for(n)
    d = run(kick_tb(bits, scheme), corner=corner, temp=temp, vdd=vdd, timeout=1800)
    return bits, sample_edges(d, n)


# ---------------------------------------------------------------- tests
def test_ports_and_defaults():
    txt = refs.netlist()
    sub = [l for l in txt.splitlines() if l.startswith(".subckt refs ")]
    assert len(sub) == 1 and sub[0].split() == [".subckt", "refs", *PORTS]
    assert ".ends refs" in txt
    assert isinstance(refs.DEFAULTS, dict) and refs.DEFAULTS
    assert refs.area_um2() <= S["refs.area_um2_max"]


def dc_point(corner, temp, vdd=3.3):
    d = run(refs.netlist() + "Vdd vdd 0 {vdd}\nXr vdd 0 vrefp vcm vrefn pad refs\n"
            ".op\n.save v(vrefp) v(vcm) v(vrefn) v(pad) i(vdd)\n",
            corner=corner, temp=temp, vdd=vdd)
    return {k: float(v[0]) for k, v in d.items()}


def test_ladder_current():
    """Typical 27 C 3.3 V: the ladder draws refs.i_ladder_ua (within the R tolerance used
    for the tap budget: 5 %)."""
    d = dc_point("typical", 27)
    assert -d["i(vdd)"] * 1e6 == pytest.approx(S["refs.i_ladder_ua"], rel=0.05)


N_VALUES = 64


@pytest.fixture(scope="module")
def values():
    pts = [(c, t) for c in CORNERS for t in TEMPS]
    return dict(zip(pts, _pmap(lambda p: kick_point(*p, N_VALUES), pts)))


def test_refs_values(values):
    """With the Cdac kick running, VREFP/VCM/VREFN at the sampling edge (mean over the
    measured cycles, i.e. incl. the average-load droop) within refs.tol_mv of loop.*_v,
    and (VREFP + VREFN)/2 - VCM within refs.cm_err_mv_max; all corners, -40/27/125 C."""
    tol, cm = S["refs.tol_mv"] * 1e-3, S["refs.cm_err_mv_max"] * 1e-3
    for (c, t), (bits, v) in values.items():
        m = {k: float(x[N_WARM:].mean()) for k, x in v.items()}
        assert abs(m["vrefp"] - S["loop.vrefp_v"]) <= tol, (c, t, m)
        assert abs(m["vcm"] - S["loop.vcm_v"]) <= tol, (c, t, m)
        assert abs(m["vrefn"] - S["loop.vrefn_v"]) <= tol, (c, t, m)
        assert abs((m["vrefp"] + m["vrefn"]) / 2 - m["vcm"]) <= cm, (c, t, m)


N_REC = 320


@pytest.fixture(scope="module")
def recovery():
    return dict(zip(CORNERS, _pmap(lambda c: kick_point(c, 27, N_REC), CORNERS)))


def test_refs_recovery(recovery):
    """Ruling R2: the bit-pattern-dependent part of VREFP - VREFN at the sampling edge
    (after a 1 vs after a 0 bit, lags 0-3) <= refs.recovery_lsb_max 16-bit LSB; the
    constant per-cycle droop is gain only. All corners, 27 C."""
    lim = S["refs.recovery_lsb_max"] * LSB_SPREAD_V
    for c, (bits, v) in recovery.items():
        dep, _ = bit_dependence(v["vrefp"] - v["vrefn"], bits)
        assert dep <= lim, (c, dep / LSB_SPREAD_V)


def test_refs_recovery_detects_bit_dependence():
    """Negative control: the metric flags a bit-dependent load (a 0 bit draws nothing)."""
    bits, v = kick_point("typical", 27, 96, scheme="onesided")
    dep, _ = bit_dependence(v["vrefp"] - v["vrefn"], bits)
    assert dep > 10 * S["refs.recovery_lsb_max"] * LSB_SPREAD_V, dep / LSB_SPREAD_V


def decap_point(corner, temp, vdd):
    """Measured C [pF] of the VREFP-VREFN and VCM decap cells at their tap voltages."""
    k = vdd / S["loop.vdd_v"]
    vp, vm, vn = S["loop.vrefp_v"] * k, S["loop.vcm_v"] * k, S["loop.vrefn_v"] * k
    f = 1e6
    net = (refs.netlist() + f"Vp p 0 dc {vp} ac 1\nVn n 0 {vn}\nVm m 0 dc {vm} ac 1\n"
           "Xd p n 0 refs_cdiff\nXv m 0 refs_cvcm\n"
           f".ac lin 1 {f} {f}\n.save i(vp) i(vm)\n")
    d = run(net, corner=corner, temp=temp, vdd=vdd)
    w = 2 * np.pi * f
    return (float(abs(d["i(vp)"][0].imag) / w * 1e12),
            float(abs(d["i(vm)"][0].imag) / w * 1e12))


def test_refs_decap():
    """MOS decaps >= refs.decap_diff_pf / refs.decap_vcm_pf at their bias, all corners,
    -40/27/125 C, VDD 3.0 V (lowest bias)."""
    pts = [(c, t) for c in CORNERS for t in TEMPS]
    for (c, t), (cd, cv) in zip(pts, _pmap(lambda p: decap_point(*p, 3.0), pts)):
        assert cd >= S["refs.decap_diff_pf"], (c, t, cd)
        assert cv >= S["refs.decap_vcm_pf"], (c, t, cv)


def _ac_tb(analysis):
    return (refs.netlist() + "Vdd vdd 0 dc {vdd} ac 1\nXr vdd 0 vrefp vcm vrefn pad refs\n"
            f"Cext pad 0 {S['refs.vcm_ext_uf_min']}u\n{analysis}\n")


def _band_rms(f, psd):
    """sqrt(integral of psd [V^2/Hz]) over loop.band_lo_hz..band_hi_hz (log interp)."""
    fl, fh = S["loop.band_lo_hz"], S["loop.band_hi_hz"]
    g = np.geomspace(fl, fh, 4000)
    p = np.exp(np.interp(np.log(g), np.log(f), np.log(psd)))
    return float(np.sqrt(np.trapezoid(p, g)))


def vcm_ac_point(corner, temp):
    """(PSRR at refs.vcm_psrr_f_hz [dB], PSRR at loop.band_lo_hz [dB], ladder in-band
    noise [uV rms], VDPWR-induced in-band noise [uV rms]) at the internal VCM node."""
    ac = run(_ac_tb(".ac dec 50 1 1e6\n.save v(vcm)"), corner=corner, temp=temp)
    nz = run(_ac_tb(".noise v(vcm) Vdd dec 50 1 1e5"), corner=corner, temp=temp)
    f, h = ac["frequency"].real, np.abs(ac["v(vcm)"])
    psrr = lambda f0: float(-20 * np.log10(np.interp(np.log(f0), np.log(f), h)))  # noqa: E731
    fl, fh = S["loop.band_lo_hz"], S["loop.band_hi_hz"]
    s_vdd = (S["refs.vdpwr_noise_uvrms"] * 1e-6) ** 2 / (fh - fl)          # white, V^2/Hz
    n_lad = _band_rms(nz["frequency"].real, nz["onoise_spectrum"].real ** 2)
    n_sup = _band_rms(f, h ** 2 * s_vdd)
    return psrr(S["refs.vcm_psrr_f_hz"]), psrr(fl), n_lad * 1e6, n_sup * 1e6


@pytest.fixture(scope="module")
def vcm_ac():
    pts = [(c, t) for c in CORNERS for t in TEMPS]
    return dict(zip(pts, _pmap(lambda p: vcm_ac_point(*p), pts)))


def test_vcm_noise(vcm_ac):
    """Ruling R4: in-band VCM noise with refs.vcm_ext_uf_min on ua[2] (through the internal
    refs.vcm_pad_r_ohm), ladder noise + refs.vdpwr_noise_uvrms of white in-band VDPWR noise,
    <= refs.vcm_noise_uvrms_max; all corners, -40/27/125 C."""
    for pt, (_, _, n_lad, n_sup) in vcm_ac.items():
        assert np.hypot(n_lad, n_sup) <= S["refs.vcm_noise_uvrms_max"], (pt, n_lad, n_sup)


def test_vcm_psrr(vcm_ac):
    """Ruling R4: VDPWR -> VCM >= refs.vcm_psrr_db_min at refs.vcm_psrr_f_hz (the
    loop.band_lo_hz value is reported in refs.txt, not asserted)."""
    for pt, (p1k, p20, _, _) in vcm_ac.items():
        assert p1k >= S["refs.vcm_psrr_db_min"], (pt, p1k)


# ---------------------------------------------------------------- results
def write_results(path=os.path.join(ANALOG, "results", "refs.txt")):
    L = ["# refs (analog/blocks/refs.py), Plan 2 Task 5. Generated by analog/blocks/test_refs.py",
         f"# area estimate {refs.area_um2():.0f} um^2 (refs.area_um2_max {S['refs.area_um2_max']:.0f})",
         "# corners: MOS corner + matched resistor corner (spice.RES_CORNER)", "",
         "## DC taps, no load [V] and ladder current [uA]",
         "# corner   T[C]  VDD   VREFP    VCM      VREFN    pad      I[uA]"]
    pts = [(c, t, v) for c in CORNERS for t in TEMPS for v in (3.0, 3.3, 3.6)]
    for (c, t, v), d in zip(pts, _pmap(lambda p: dc_point(*p), pts)):
        L.append(f"{c:8s}  {t:4d}  {v:.1f}  {d['v(vrefp)']:.4f}  {d['v(vcm)']:.4f}  "
                 f"{d['v(vrefn)']:.4f}  {d['v(pad)']:.4f}  {-d['i(vdd)'] * 1e6:6.1f}")
    L += ["", f"## with the Cdac kick ({S['refs.kick_ff']} fF/side, {N_VALUES} cycles, 3.3 V): "
          "mean at the sampling edge - loop.*_v [mV], CM error [mV] "
          f"(tol {S['refs.tol_mv']:.0f} / cm {S['refs.cm_err_mv_max']:.0f})",
          "# corner   T[C]   dVREFP   dVCM    dVREFN   CMerr"]
    pts = [(c, t) for c in CORNERS for t in TEMPS]
    for (c, t), (bits, v) in zip(pts, _pmap(lambda p: kick_point(*p, N_VALUES), pts)):
        m = {k: float(x[N_WARM:].mean()) for k, x in v.items()}
        L.append(f"{c:8s}  {t:4d}  {(m['vrefp'] - S['loop.vrefp_v']) * 1e3:+7.2f}  "
                 f"{(m['vcm'] - S['loop.vcm_v']) * 1e3:+7.2f}  "
                 f"{(m['vrefn'] - S['loop.vrefn_v']) * 1e3:+7.2f}  "
                 f"{((m['vrefp'] + m['vrefn']) / 2 - m['vcm']) * 1e3:+6.2f}")
    L += ["", f"## recovery (ruling R2), {N_REC} random bits, 27 C: bit-dependent part of "
          f"VREFP-VREFN at the sampling edge, LSB = 2*spread/2^16 = {LSB_SPREAD_V * 1e6:.1f} uV "
          f"(limit {S['refs.recovery_lsb_max']} LSB); per-cycle droop and ripple for reference",
          "# corner   dep[LSB] (lag0 lag1 lag2 lag3)          mean(VREFP-VREFN)-spread[mV]  p-p[uV]"]
    for c, (bits, v) in zip(CORNERS, _pmap(lambda c: kick_point(c, 27, N_REC), CORNERS)):
        e = v["vrefp"] - v["vrefn"]
        dep, lags = bit_dependence(e, bits)
        ee = e[N_WARM:]
        L.append(f"{c:8s}  {dep / LSB_SPREAD_V:7.4f}  ("
                 + " ".join(f"{x / LSB_SPREAD_V:.4f}" for x in lags) + ")   "
                 f"{(ee.mean() - SPREAD) * 1e3:+8.3f}   {np.ptp(ee) * 1e6:8.2f}")
    bits, v = kick_point("typical", 27, 96, scheme="onesided")
    dep, _ = bit_dependence(v["vrefp"] - v["vrefn"], bits)
    L.append(f"# negative control (a 0 bit draws no charge): {dep / LSB_SPREAD_V:.1f} LSB")
    L += ["", "## MOS decap at VDD 3.0 V taps [pF] (limits "
          f"{S['refs.decap_diff_pf']:.0f} / {S['refs.decap_vcm_pf']:.0f})",
          "# corner   T[C]   C_vrefp-vrefn   C_vcm"]
    for (c, t), (cd, cv) in zip(pts, _pmap(lambda p: decap_point(*p, 3.0), pts)):
        L.append(f"{c:8s}  {t:4d}   {cd:8.2f}   {cv:8.2f}")
    L += ["", f"## VCM with {S['refs.vcm_ext_uf_min']:.0f} uF on ua[2] via "
          f"{S['refs.vcm_pad_r_ohm']:.0f} ohm: PSRR [dB] at {S['refs.vcm_psrr_f_hz']:.0f} Hz "
          f"(limit {S['refs.vcm_psrr_db_min']:.0f}) and {S['loop.band_lo_hz']:.0f} Hz (reported); "
          f"in-band noise [uV rms] (limit {S['refs.vcm_noise_uvrms_max']:.0f}): ladder, "
          f"{S['refs.vdpwr_noise_uvrms']:.0f} uV VDPWR, total",
          "# corner   T[C]   PSRR_1k  PSRR_20  n_ladder  n_supply  n_total"]
    for (c, t), (p1, p20, nl, ns) in zip(pts, _pmap(lambda p: vcm_ac_point(*p), pts)):
        L.append(f"{c:8s}  {t:4d}   {p1:6.1f}   {p20:6.1f}   {nl:7.3f}   {ns:7.3f}   "
                 f"{np.hypot(nl, ns):7.3f}")
    open(path, "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    write_results()
