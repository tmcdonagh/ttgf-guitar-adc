# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""OTA1 / OTA2 + SC CMFB tests (Plan 2 Task 6). Limits: analog/specs.yaml ota1.*, ota2.*,
cmfb.*, loop.*.

    .venv/bin/pytest analog/blocks/test_ota.py -q
    .venv/bin/python analog/blocks/test_ota.py        -> analog/results/ota1.txt, ota1.png

Every OTA is fed by the real bias block (bias.netlist(), ibn_ota1 / ibn_ota2 into `ibias`),
except test_settle_half_bias, which replaces it by an ideal sink of LO_BIAS x the nominal
current (bias.i_ota1_ua). Ruling R21: LO_BIAS = 1 - bias.i_spread_lo_pct_max / 100 (-45 %,
the bias block's measured low end is -39.2 %); it was 0.5 (-50 %, the plan risk 4 case)
before. Simulated, not a gm x 0.6 estimate. Grid: the 5 MOS corners x -40/27/125 C (resistor corner per
spice.RES_CORNER: the OTA has no resistors, only the bias does; the bias's low-current
cross corners are bounded by the -45 % test), VDD 3.3 V except test_dc_gain_over_swing
(VDD 3.0 V, where ota1.swing_vpk_diff is defined, VCM = VDD/2). test_dc_gain_over_swing
also runs the full 15-point MOS x resistor cross (ruling R7): the +90 % bias-current end
(res_ff) is where the output headroom is smallest.

Testbenches
-----------
- Open loop (gain, GBW/PM, noise, parasitic caps): CMFB = its DC/AC equivalent, an ideal
  B-source cmfb_ctl = ibias + (out CM - VCM) (what the SC CMFB settles to). DC: the outputs
  are fed back to the opposite inputs through 1 GH (unity DC feedback, open at AC), AC
  enters through 1 F caps from +-0.5 x Vac. Load per side: cl_pf - cout_ff_max (the OTA's
  own drain caps are the rest of cl_pf, test_parasitic_caps).
- DC gain: open loop, ideal inputs VCM +- vid/2, vid swept over the transfer (two passes),
  gain = d vod / d vid, minimum over |vod| <= swing_vpk_diff.
- SC settling (the real phi2 network): per side Cs + Cdac from the bottom-plate source
  through RON = switches.rc_ns_max / (Cs + Cdac) (the TG spec) onto the summing node, Cp =
  loop.cp_ff - cin_ff_max explicit (the OTA's own input cap is the rest), Ci (with 100 Gohm
  for DC) to the opposite output, output load cl_pf - series(Ci, Cs + Cdac + Cp) -
  cmfb.cc_ff - cout_ff_max explicit, and the real sc_cmfb clocked at loop.fs_hz (phi1 =
  loop phi1, refresh in phi2, non-overlap clockgen.nonoverlap_ns_max). The CMFB starts from
  its steady state (ideal CMFB switched off after the first period). A pre-step at a phi2
  start brings vod to swing - step, the measured step at a later phi2 start takes it to
  +swing (ota1.step_vpk_diff, ending at ota1.swing_vpk_diff: the top of the range).
  Settling time: from the phi2 start to the last time |vod - final| > settle_pct x step.
- CMFB step (OTA1 and OTA2): same network, no differential step; the CMFB's vcm input
  steps by +-cmfb.step_mv. Output CM sampled at the end of each period.
- test_pair_gm_spread: rulings R6/R9 re-checked on the real input device XP1 (fed by the
  real bias) over the full cross x temps x VDD 3.0-3.6.
- test_noise_inband: ota1.noise_uvrms_max = 11 (ruling R11: the pair's 1/f x input-cap
  limit, ota.py docstring).
"""
import functools
import os
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ANALOG = os.path.dirname(HERE)
sys.path[:0] = [HERE, ANALOG, os.path.join(ANALOG, "sim")]

import specs  # noqa: E402
from spice import CORNERS, RES_CORNERS, run  # noqa: E402
from devices import size_for  # noqa: E402
import bias  # noqa: E402
import cmfb  # noqa: E402
import ota  # noqa: E402

S = specs.load()
TEMPS = (-40, 27, 125)
GRID = tuple((c, t) for c in CORNERS for t in TEMPS)
CROSS = tuple((c, t, rc) for c in CORNERS for rc in RES_CORNERS for t in TEMPS)
JOBS = 1                         # the loop campaign holds the other simulation slot
PORTS = ("vdd", "vss", "inp", "inn", "outp", "outn", "cmfb_ctl", "ibias")
CMFB_PORTS = ("outp", "outn", "vcm", "vbias_ref", "ctl", "phi1", "phi2", "phi1b", "phi2b",
              "vdd", "vss")
T_CLK = 1 / S["loop.fs_hz"]
T_HALF = T_CLK / 2
T_NO = S["clockgen.nonoverlap_ns_max"] * 1e-9
T_EDGE = 0.2e-9
RON = S["switches.rc_ns_max"] * 1e-9 / ((S["loop.cs_ff"] + S["loop.cdac_ff"]) * 1e-15)
BIAS_OUTS = ("ibn_ota1", "ibn_ota2", "ibn_inbuf", "ibn_probebuf")
LO_BIAS = 1 - S["bias.i_spread_lo_pct_max"] / 100    # R21: test_settle_half_bias stress


def _cfg(name):
    """Per-OTA network: caps in fF, limits from specs.yaml."""
    k = S["ota2.scale"] if name == "ota2" else 1.0
    if name == "ota1":
        cin, ci = S["loop.cs_ff"] + S["loop.cdac_ff"], S["loop.ci_ff"]
    else:
        cin, ci = S["loop.cs2_ff"] + S["loop.cdac2_ff"], S["loop.ci2_ff"]
    cp = S["loop.cp_ff"] * k
    c = dict(name=name, scale=k, ibn=f"ibn_{name}", i_ua=S[f"bias.i_{name}_ua"],
             cin=cin, ci=ci, cp=cp, cl=S[f"{name}.cl_pf"] * 1e3,
             cc=S["cmfb.cc_ff"] * k, cs=S["cmfb.cs_ff"] * k,
             cin_max=S["ota1.cin_ff_max"] * k, cout_max=S["ota1.cout_ff_max"] * k,
             gain_db_min=S[f"{name}.gain_db_min"], gbw_mhz_min=S[f"{name}.gbw_mhz_min"],
             settle_pct=S[f"{name}.settle_pct"], settle_ns_max=S[f"{name}.settle_ns_max"],
             area_max=S[f"{name}.area_um2_max"])
    c["series"] = ci * (cin + cp) / (ci + cin + cp)
    c["beta"] = ci / (ci + cin + cp)
    c["cl_ext"] = c["cl"] - c["series"] - c["cc"] - c["cout_max"]
    return c


def _pmap(fn, pts):
    with ThreadPoolExecutor(max_workers=JOBS) as ex:
        return list(ex.map(fn, pts))


def _bias_lines(cfg, half=False):
    """The real bias block into `ib`, or (half) an ideal sink of LO_BIAS x the nominal."""
    if half:
        return [f"Ib ib 0 {LO_BIAS * cfg['i_ua']}u"]
    nodes = ["ib" if o == cfg["ibn"] else f"bo_{o}" for o in BIAS_OUTS]
    return ([bias.netlist(), "Xb vdd 0 " + " ".join(nodes) + " bias"]
            + [f"Vbo_{o} bo_{o} 0 0.6" for o in BIAS_OUTS if o != cfg["ibn"]])


def _head(cfg, half=False):
    txt = ota.still(ota.netlist(chop=True)) if cfg["name"] == "ota1" else ota.netlist(cfg["scale"])
    return ([txt, "Vdd vdd 0 {vdd}", "Vcm vcm 0 {vdd/2}"]
            + _bias_lines(cfg, half))


IDEAL_CMFB = "Bcm ctl 0 v=v(ib)+0.5*(v(outp)+v(outn))-v(vcm)"


# ---------------------------------------------------------------- open loop
def _tb_open(cfg, analysis, drive="in", half=False):
    """OTA in open loop (unity DC feedback through 1 GH). drive="in": AC differential input
    Vac through 1 F caps; drive="out": AC on the outputs (inputs AC-grounded) for Cout."""
    L = _head(cfg, half) + [
        "Xo vdd 0 inp inn outp outn ctl ib ota_fc", IDEAL_CMFB,
        "Lfp inp outn 1e9", "Lfn inn outp 1e9",
        "Vac vac 0 dc 0 ac 1", "Eap acp 0 vac 0 0.5", "Ean acn 0 vac 0 -0.5"]
    if drive == "in":
        L += ["Ccp acp xip 1", "Vsip xip inp 0", "Ccn acn inn 1",
              f"Clp outp 0 {cfg['cl'] - cfg['cout_max']}f",
              f"Cln outn 0 {cfg['cl'] - cfg['cout_max']}f"]
    else:
        L += ["Ccp 0 inp 1", "Ccn 0 inn 1",
              "Cop acp xop 1", "Vsop xop outp 0", "Con acn outn 1"]
    return "\n".join(L + [analysis]) + "\n"


def ac_point(cfg, corner, temp):
    """Open-loop A(f) = vod / vid: DC gain [dB], unity-gain frequency [Hz], PM [deg]."""
    d = run(_tb_open(cfg, ".ac dec 40 10 10e9\n.save v(outp) v(outn) v(inp) v(inn)"),
            corner=corner, temp=temp)
    f = d["frequency"].real
    a = (d["v(outp)"] - d["v(outn)"]) / (d["v(inp)"] - d["v(inn)"])
    mag, ph = np.abs(a), np.unwrap(np.angle(a))
    i = int(np.nonzero(mag < 1)[0][0])
    x = (0 - np.log(mag[i - 1])) / (np.log(mag[i]) - np.log(mag[i - 1]))
    fu = float(np.exp(np.log(f[i - 1]) + x * (np.log(f[i]) - np.log(f[i - 1]))))
    phu = ph[i - 1] + x * (ph[i] - ph[i - 1])
    return dict(a0_db=float(20 * np.log10(mag[0])), fu=fu, pm=float(180 + np.degrees(phu)),
                f=f, a=a)


def noise_point(cfg, corner, temp):
    """Input-referred differential noise, integrated over loop.band_lo_hz..band_hi_hz [V rms]
    and the spectrum (f, V/sqrt(Hz))."""
    lo, hi = S["loop.band_lo_hz"], S["loop.band_hi_hz"]
    d = run(_tb_open(cfg, f".noise v(outp,outn) Vac dec 50 {lo} {hi}"), corner=corner, temp=temp)
    f, vn = d["frequency"].real, d["inoise_spectrum"].real
    return dict(vrms=float(np.sqrt(np.trapezoid(vn ** 2, f))), f=f, vn=vn)


def cap_point(cfg, corner, temp, f_hz=1e6):
    """The OTA's own input cap (per side, differential drive, incl. Miller) and output cap
    (per side, inputs AC-grounded) [fF], from the AC current at f_hz."""
    an = f".ac lin 1 {f_hz} {f_hz}\n"
    di = run(_tb_open(cfg, an + ".save i(vsip) v(inp)", "in"), corner=corner, temp=temp)
    do = run(_tb_open(cfg, an + ".save i(vsop) v(outp)", "out"), corner=corner, temp=temp)
    w = 2 * np.pi * f_hz
    cin = float((di["i(vsip)"][0] / di["v(inp)"][0]).imag / w * 1e15)
    cout = float((do["i(vsop)"][0] / do["v(outp)"][0]).imag / w * 1e15)
    return dict(cin_ff=cin, cout_ff=cout)


def _tb_dc(cfg, lo, hi, n):
    L = _head(cfg) + [
        "Xo vdd 0 inp inn outp outn ctl ib ota_fc", IDEAL_CMFB,
        "Vid vid 0 0", "Bip inp 0 v=v(vcm)+0.5*v(vid)", "Bin inn 0 v=v(vcm)-0.5*v(vid)",
        f".dc Vid {lo} {hi} {(hi - lo) / n}", ".save v(vid) v(outp) v(outn)"]
    return "\n".join(L) + "\n"


def gain_over_swing(cfg, corner, temp, res_corner=None, vdd=3.0):
    """Minimum incremental DC gain [dB] over |vod| <= ota1.swing_vpk_diff, and the curve."""
    sw = S["ota1.swing_vpk_diff"]

    def sweep(lo, hi, n):
        d = run(_tb_dc(cfg, lo, hi, n), corner=corner, temp=temp, vdd=vdd,
                res_corner=res_corner)
        return d["v(vid)"], d["v(outp)"] - d["v(outn)"]

    vid, vod = sweep(-0.05, 0.05, 1000)
    if vod.min() > -sw or vod.max() < sw:
        return dict(gain_db=-np.inf, vid=vid, vod=vod)
    a, b = vid[np.nonzero(vod >= -sw)[0][0] - 1], vid[np.nonzero(vod <= sw)[0][-1] + 1]
    vid, vod = sweep(a, b, 400)
    g = np.gradient(vod, vid)
    m = np.abs(vod) <= sw
    return dict(gain_db=float(20 * np.log10(g[m].min())), vid=vid, vod=vod)


# ---------------------------------------------------------------- SC network
def _phase(t_on, t_off):
    """PULSE high from t_on to t_off in every period."""
    return (f"pulse(0 {{vdd}} {t_on:.6g} {T_EDGE:.3g} {T_EDGE:.3g} "
            f"{t_off - t_on - T_EDGE:.6g} {T_CLK:.6g})")


def _t_phi2(k):
    return k * T_CLK + T_HALF + T_NO / 2


def _tb_sc(cfg, steps, t_stop, half=False, vcm_step=None):
    """SC phi2 network (module docstring). steps: [(t, vod_target)] bottom-plate PWL in vod
    units; vcm_step: (t, dv) on the CMFB's vcm input."""
    b = cfg["ci"] / cfg["cin"]                 # bottom-plate diff per volt of vod
    pwl = ["0 0"]
    for t, v in steps:
        prev = pwl[-1].split()[1]
        pwl += [f"{t:.6g} {prev}", f"{t + T_EDGE:.6g} {v * b:.6g}"]
    t_init = T_CLK - T_NO
    L = _head(cfg, half) + [
        "Xo vdd 0 sp sn outp outn ctl ib ota_fc",
        cmfb.netlist(cfg["cc"], cfg["cs"]),
        "Xc outp outn vref ib ctl p1 p2 p1b p2b vdd 0 sc_cmfb",
        f"Vp1 p1 0 {_phase(T_NO / 2, T_HALF - T_NO / 2)}",
        f"Vp2 p2 0 {_phase(T_HALF + T_NO / 2, T_CLK - T_NO / 2)}",
        "Bp1b p1b 0 v=v(vdd)-v(p1)", "Bp2b p2b 0 v=v(vdd)-v(p2)",
        (f"Bvref vref 0 v=v(vcm)+v(dvcm)" if vcm_step else "Evref vref 0 vcm 0 1"),
        (f"Vdvcm dvcm 0 pwl(0 0 {vcm_step[0]:.6g} 0 {vcm_step[0] + T_EDGE:.6g} {vcm_step[1]})"
         if vcm_step else ""),
        f"Vst st 0 pwl({' '.join(pwl)})",
        "Bbp bp 0 v=v(vcm)+0.5*v(st)", "Bbn bn 0 v=v(vcm)-0.5*v(st)",
        f"Rsp bp bpi {RON:.6g}", f"Rsn bn bni {RON:.6g}",
        f"Cinp bpi sp {cfg['cin']}f", f"Cinn bni sn {cfg['cin']}f",
        f"Cpp sp 0 {cfg['cp'] - cfg['cin_max']}f", f"Cpn sn 0 {cfg['cp'] - cfg['cin_max']}f",
        f"Cip sp outn {cfg['ci']}f", f"Cin sn outp {cfg['ci']}f",
        "Rdp sp outn 1e11", "Rdn sn outp 1e11",
        f"Clp outp 0 {cfg['cl_ext']}f", f"Cln outn 0 {cfg['cl_ext']}f",
        "* the CMFB starts from its steady state: ideal CMFB on ctl until t_init",
        "Binit ninit 0 v=v(ib)+0.5*(v(outp)+v(outn))-v(vcm)",
        "Sinit ctl ninit swc 0 swinit",
        f"Vswc swc 0 pwl(0 1 {t_init:.6g} 1 {t_init + T_EDGE:.6g} 0)",
        ".model swinit sw vt=0.5 vh=0 ron=100 roff=1e15",
        ".options reltol=1e-4",
        f".tran 0.05n {t_stop:.6g} 0 0.05n",
        ".save v(outp) v(outn) v(ctl) v(ib) v(vref)"]
    return "\n".join(L) + "\n"


def settle_point(cfg, corner, temp, half=False, pct=None):
    """Settling time [s] of the measured step to pct (default cfg settle_pct) and traces."""
    pct = cfg["settle_pct"] if pct is None else pct
    sw, st = S["ota1.swing_vpk_diff"], S["ota1.step_vpk_diff"]
    t1, t0 = _t_phi2(1), _t_phi2(3)
    # final value: the same phase two periods later (the CMFB's phi1 charge sharing and the
    # switch edges in between disturb vod, which the integrator restores)
    t_fin = t0 + 2 * T_CLK + T_HALF - 2 * T_NO
    t_stop = t_fin + T_NO
    d = run(_tb_sc(cfg, [(t1, sw - st), (t0, sw)], t_stop, half), corner=corner, temp=temp)
    t, vod = d["time"], d["v(outp)"] - d["v(outn)"]
    final = float(np.mean(vod[(t > t_fin - 10e-9) & (t <= t_fin)]))
    tol = pct / 100 * st
    bad = np.nonzero((t >= t0) & (t <= t0 + T_HALF - T_NO) & (np.abs(vod - final) > tol))[0]
    ts = float(t[min(bad[-1] + 1, len(t) - 1)] - t0) if len(bad) else 0.0
    cm = 0.5 * (d["v(outp)"] + d["v(outn)"])
    w = (t >= t0) & (t <= t0 + T_HALF - T_NO)
    sr = float(np.max(np.gradient(vod[w], t[w]))) / 2           # per output [V/s]
    return dict(t_settle=ts, final=final, t=t, vod=vod, t0=t0, cm=cm, sr=sr,
                vstart=float(np.interp(t0, t, vod)))


def cm_step_point(cfg, corner, temp, dv):
    """Output CM after a dv step of the CMFB's vcm input: samples at the end of each period,
    settling time [s] to cmfb.settle_pct, overshoot [fraction of |dv|], CM error [V]."""
    t_step = 2 * T_CLK
    t_stop = t_step + S["cmfb.settle_ns_max"] * 1e-9 + 1.5e-6
    d = run(_tb_sc(cfg, [], t_stop, vcm_step=(t_step, dv)), corner=corner, temp=temp)
    t, cm = d["time"], 0.5 * (d["v(outp)"] + d["v(outn)"])
    ref = d["v(vref)"]
    tk = np.arange(1, int(t_stop / T_CLK)) * T_CLK - T_NO   # end of each phi2
    cmk, refk = np.interp(tk, t, cm), np.interp(tk, t, ref)
    before, after = tk < t_step, tk > t_step
    final = float(np.mean(cmk[after][-4:]))
    err = (cmk[after] - final) * np.sign(dv)
    tol = S["cmfb.settle_pct"] / 100 * abs(dv)
    bad = np.nonzero(np.abs(err) > tol)[0]
    ts = float(tk[after][bad[-1] + 1] - t_step) if len(bad) else 0.0
    e = np.abs(cmk[after] - final)
    return dict(t_settle=ts, overshoot=float(max(0.0, err.max()) / abs(dv)),
                rise=float(np.max(np.diff(e))) if len(e) > 1 else 0.0,
                cm_err=float(max(abs(cmk[before][-1] - refk[before][-1]),
                                 abs(final - refk[after][-1]))),
                tk=tk, cmk=cmk, t=t, cm=cm)


def gm_point(corner, temp, i_ua, scale=1.0):
    """(gm [S] of one input device, OTA supply current incl. its ibias current [A]) with an
    ideal i_ua sink on ibias."""
    L = [ota.netlist(scale), "Vdd vdd 0 {vdd}", "Vcm vcm 0 {vdd/2}", f"Ib ib 0 {i_ua}u",
         "Xo vdd 0 inp inn outp outn ctl ib ota_fc", IDEAL_CMFB,
         "Lfp inp outn 1e9", "Lfn inn outp 1e9", ".op", ".save @m.xo.xp1.m0[gm] i(vdd)"]
    d = run("\n".join(L) + "\n", corner=corner, temp=temp)
    return float(abs(d["@m.xo.xp1.m0[gm]"][0])), float(-d["i(vdd)"][0])


# ---------------------------------------------------------------- grids (shared)
@functools.cache
def grid(kind, name="ota1"):
    cfg = _cfg(name)
    fn = {"ac": lambda p: ac_point(cfg, *p),
          "noise": lambda p: noise_point(cfg, *p),
          "settle": lambda p: settle_point(cfg, *p),
          "settle_half": lambda p: settle_point(cfg, *p, half=True,
                                                pct=S["ota1.settle_half_bias_pct"]),
          "cm_up": lambda p: cm_step_point(cfg, *p, S["cmfb.step_mv"] * 1e-3),
          "cm_dn": lambda p: cm_step_point(cfg, *p, -S["cmfb.step_mv"] * 1e-3),
          "caps": lambda p: cap_point(cfg, *p),
          "gm_half": lambda p: (gm_point(*p, cfg["i_ua"]), gm_point(*p, 0.5 * cfg["i_ua"]))}
    if kind == "gain":
        return dict(zip(CROSS, _pmap(lambda p: gain_over_swing(cfg, p[0], p[1], p[2]), CROSS)))
    return dict(zip(GRID, _pmap(fn[kind], GRID)))


# ---------------------------------------------------------------- tests
def test_ports():
    txt = ota.netlist()
    assert txt.splitlines()[0].split() == [".subckt", "ota_fc", *PORTS]
    assert txt.rstrip().endswith(".ends ota_fc")
    c = cmfb.netlist(S["cmfb.cc_ff"], S["cmfb.cs_ff"])
    assert c.splitlines()[0].split() == [".subckt", "sc_cmfb", *CMFB_PORTS]
    assert isinstance(ota.DEFAULTS, dict) and ota.DEFAULTS


def _parse(line):
    f = {kv.split("=")[0]: kv.split("=")[1] for kv in line.split() if "=" in kv}
    return float(f["w"].rstrip("u")), float(f["l"].rstrip("u")), int(f["m"])


def test_scale_multiplies_every_w():
    """OTA2 = OTA1 with ota2.scale x every device's units (the two small cascode-bias diodes
    keep W and stretch L by 1/scale instead, ota._diode)."""
    k = S["ota2.scale"]
    a, b = ota.netlist(), ota.netlist(k)
    for la, lb in zip(a.splitlines(), b.splitlines()):
        if not la.startswith("X"):
            continue
        (wa, la_, ma), (wb, lb_, mb) = _parse(la), _parse(lb)
        if la.split()[0] in ("XNC", "XPC"):
            assert (wb, mb) == (wa, ma) and lb_ == pytest.approx(la_ / k), la
        else:
            assert (wb, lb_) == (wa, la_) and mb == pytest.approx(ma * k), la


def test_sizes_from_gmid():
    """The DEFAULTS widths are devices.size_for at their design gm/ID (ota.py docstring)."""
    d, u = ota.DEFAULTS, 1e-6
    i = ota.currents_ua()
    i_unit = S["bias.i_ota1_ua"] / d["n_d"]
    for w, dev, L, g, i_a in ((d["w_in"], "pfet_03v3", d["l_in"], S["bias.fom_gm_id"],
                               S["bias.fom_id_ua"]),
                              (d["w_pu"], "pfet_03v3", d["l_s"], 10, i_unit),
                              (d["w_nu"], "nfet_03v3", d["l_sink"], 8, i_unit),
                              (d["w_cn"], "nfet_03v3", d["l_cn"], 14.7, i["top"] / d["top_trim"]),
                              (d["w_cp"], "pfet_03v3", d["l_cp"], 12.1, i["top"] / d["top_trim"])):
        assert w == pytest.approx(size_for(dev, L, g, i_a * u), rel=0.03), (dev, L, g)
    assert d["l_in"] == S["bias.fom_l_um"]
    assert i["sink"] == pytest.approx(i["pair"] + i["top"] / d["top_trim"])
    assert i["top"] / d["top_trim"] > i["pair"]        # cascodes never cut off in slew
    assert i["tail"] == S["ota1.i_tail_ua"]


def test_area():
    assert ota.area_um2() <= S["ota1.area_um2_max"]
    assert ota.area_um2(S["ota2.scale"]) <= S["ota2.area_um2_max"]
    assert cmfb.area_both_um2() <= S["cmfb.area_um2_max"]


def pair_gm_grid():
    """gm of OTA1's real input device XP1 (fed by the real bias) over the full MOS x
    resistor cross x -40/27/125 C x VDD 3.0/3.3/3.6 (open-loop testbench, .dc on VDD)."""
    net = _tb_open(_cfg("ota1"), ".dc Vdd 3.0 3.6 0.3\n.save @m.xo.xch.xp1.m0[gm]")
    net = net.replace("Vdd vdd 0 {vdd}", "Vdd vdd 0 3.3")
    res = _pmap(lambda p: run(net, corner=p[0], temp=p[1], res_corner=p[2]), CROSS)
    return {p: np.abs(d["@m.xo.xch.xp1.m0[gm]"]) for p, d in zip(CROSS, res)}


@pytest.mark.slow
def test_pair_gm_spread():
    """Rulings R6/R9 re-check with the real pair: XP1's gm within bias.spread_pct_max of its
    typical / res_typical / 27 C / 3.3 V value."""
    g = pair_gm_grid()
    g0 = g[("typical", 27, "res_typical")][1]
    worst = max(float(np.max(np.abs(v / g0 - 1))) for v in g.values())
    assert worst <= S["bias.spread_pct_max"] / 100, worst


@pytest.mark.slow
def test_dc_gain_over_swing():
    """Gain >= ota1.gain_db_min over |vod| <= ota1.swing_vpk_diff at VDD 3.0 V, full
    MOS x resistor cross x -40/27/125 C."""
    bad = {p: r["gain_db"] for p, r in grid("gain").items()
           if r["gain_db"] < S["ota1.gain_db_min"]}
    assert not bad, bad


@pytest.mark.slow
def test_gbw_pm():
    bad = {p: (r["fu"] / 1e6, r["pm"]) for p, r in grid("ac").items()
           if r["fu"] < S["ota1.gbw_mhz_min"] * 1e6 or r["pm"] < S["ota1.pm_deg_min"]}
    assert not bad, bad


def test_parasitic_caps():
    """The OTA's own input / output caps at the ff corner (all temps) within the shares of
    loop.cp_ff / cl_pf that the settling testbench leaves to it (ota1.cin/cout_ff_max)."""
    for t in TEMPS:
        r = cap_point(_cfg("ota1"), "ff", t)
        assert 0 < r["cin_ff"] <= S["ota1.cin_ff_max"], (t, r)
        assert 0 < r["cout_ff"] <= S["ota1.cout_ff_max"], (t, r)


@pytest.mark.slow
def test_settle_in_budget():
    lim = S["ota1.settle_ns_max"] * 1e-9
    bad = {p: r["t_settle"] * 1e9 for p, r in grid("settle").items() if r["t_settle"] > lim}
    assert not bad, bad


@pytest.mark.slow
def test_settle_half_bias():
    """Bias at the bias block's low limit (R21: ideal sink of LO_BIAS = 1 -
    bias.i_spread_lo_pct_max / 100 = 0.55 x bias.i_ota1_ua): ota1.settle_half_bias_pct within
    ota1.settle_half_bias_ns_max (the measured charge-transfer window minus a guard)."""
    lim = S["ota1.settle_half_bias_ns_max"] * 1e-9
    bad = {p: r["t_settle"] * 1e9 for p, r in grid("settle_half").items() if r["t_settle"] > lim}
    assert not bad, bad


@pytest.mark.slow
def test_noise_inband():
    lim = S["ota1.noise_uvrms_max"] * 1e-6
    bad = {p: r["vrms"] * 1e6 for p, r in grid("noise").items() if r["vrms"] > lim}
    assert not bad, bad


@pytest.mark.slow
@pytest.mark.parametrize("name", ["ota1", "ota2"])
@pytest.mark.parametrize("kind", ["cm_up", "cm_dn"])
def test_cmfb_step_no_burst(kind, name):
    """+-cmfb.step_mv on the CMFB's vcm: output CM settles to cmfb.settle_pct within
    cmfb.settle_ns_max, monotonically (overshoot <= cmfb.overshoot_pct_max, the per-period
    error never grows by more than the settle band), and sits within cmfb.cm_err_mv_max of
    the reference before and after."""
    dv = S["cmfb.step_mv"] * 1e-3
    tol = S["cmfb.settle_pct"] / 100 * dv
    for p, r in grid(kind, name).items():
        assert r["t_settle"] <= S["cmfb.settle_ns_max"] * 1e-9, (p, r["t_settle"])
        assert r["overshoot"] <= S["cmfb.overshoot_pct_max"] / 100, (p, r["overshoot"])
        assert r["rise"] <= tol, (p, r["rise"])
        assert r["cm_err"] <= S["cmfb.cm_err_mv_max"] * 1e-3, (p, r["cm_err"])


@pytest.mark.slow
def test_ota2_scaled():
    """OTA2 = ota_fc at ota2.scale on ibn_ota2: gain >= ota2.gain_db_min over the swing
    (VDD 3.0 V), GBW >= ota2.gbw_mhz_min at ota2.cl_pf with PM >= ota1.pm_deg_min, and
    ota2.settle_pct within ota2.settle_ns_max in the int2 network (Cs2 + Cdac2, Ci2)."""
    cfg = _cfg("ota2")
    bad = {}
    for p, r in grid("gain", "ota2").items():
        if r["gain_db"] < cfg["gain_db_min"]:
            bad[("gain",) + p] = r["gain_db"]
    for p, r in grid("ac", "ota2").items():
        if r["fu"] < cfg["gbw_mhz_min"] * 1e6 or r["pm"] < S["ota1.pm_deg_min"]:
            bad[("ac",) + p] = (r["fu"] / 1e6, r["pm"])
    for p, r in grid("settle", "ota2").items():
        if r["t_settle"] > cfg["settle_ns_max"] * 1e-9:
            bad[("settle",) + p] = r["t_settle"] * 1e9
    assert not bad, bad


# ---------------------------------------------------------------- results
def _rng(vals, fmt):
    v = list(vals)
    return f"{fmt.format(min(v))} .. {fmt.format(max(v))}"


def write_results(path=os.path.join(ANALOG, "results", "ota1.txt"),
                  png=os.path.join(ANALOG, "results", "ota1.png")):
    c1, c2 = _cfg("ota1"), _cfg("ota2")
    i = ota.currents_ua()
    L = ["# OTA1 / OTA2 (analog/blocks/ota.py, cmfb.py), Plan 2 Task 6. Generated by "
         "analog/blocks/test_ota.py",
         "# grid: 5 MOS corners x -40/27/125 C (res corner per spice.RES_CORNER), VDD 3.3 V;"
         " gain: full MOS x res cross, VDD 3.0 V",
         f"# area estimate OTA1 {ota.area_um2():.0f} um^2 (ota1.area_um2_max "
         f"{S['ota1.area_um2_max']:.0f}), OTA2 {ota.area_um2(S['ota2.scale']):.0f} "
         f"(ota2.area_um2_max {S['ota2.area_um2_max']:.0f}), both CMFBs "
         f"{cmfb.area_both_um2():.0f} (cmfb.area_um2_max {S['cmfb.area_um2_max']:.0f})",
         f"# nominal currents (ideal mirrors, ibias {S['bias.i_ota1_ua']:.0f} uA): tail "
         f"{i['tail']:.0f}, pair {i['pair']:.0f}/side, top {i['top']:.1f}/side, sink "
         f"{i['sink']:.0f}/side, legs 3 x {i['leg']:.0f}; OTA1 supply {i['total']:.0f} uA",
         f"# settling network (fF/side): Cs+Cdac {c1['cin']:.0f}, Ci {c1['ci']:.0f}, Cp "
         f"explicit {c1['cp'] - c1['cin_max']:.0f} (+ the OTA's own), load explicit "
         f"{c1['cl_ext']:.0f} + CMFB Cc {c1['cc']:.0f} (+ own), beta {c1['beta']:.3f}, "
         f"RON {RON:.0f} ohm", ""]
    gain = {n: grid("gain", n) for n in ("ota1", "ota2")}
    ac = {n: grid("ac", n) for n in ("ota1", "ota2")}
    st = {n: grid("settle", n) for n in ("ota1", "ota2")}
    half, noise, gmh = grid("settle_half"), grid("noise"), grid("gm_half")
    cmu, cmd = grid("cm_up"), grid("cm_dn")
    L += ["## OTA1 per corner (VDD 3.3 V unless noted)",
          "# corner   T[C]  gain_min[dB]  A0[dB]  GBW[MHz]  PM[deg]  settle[ns]  SR[V/us]"
          "  half[ns]  gm_half/gm  I_dd[uA]  noise[uVrms]  CM+200 ts[ns]/ov[%]/err[mV]"
          "  CM-200 ts/ov/err"]
    for p in GRID:
        g = min(gain["ota1"][(p[0], p[1], rc)]["gain_db"] for rc in RES_CORNERS)
        a, s_, h, n = ac["ota1"][p], st["ota1"][p], half[p], noise[p]
        (gf, idd), (gh, _) = gmh[p]
        u, dn = cmu[p], cmd[p]
        L.append(f"{p[0]:8s} {p[1]:5d}  {g:11.1f}  {a['a0_db']:6.1f}  {a['fu'] / 1e6:8.1f}  "
                 f"{a['pm']:7.1f}  {s_['t_settle'] * 1e9:10.1f}  {s_['sr'] / 1e6:8.1f}  "
                 f"{h['t_settle'] * 1e9:8.1f}  {gh / gf:10.3f}  {idd * 1e6:8.0f}  "
                 f"{n['vrms'] * 1e6:12.2f}  {u['t_settle'] * 1e9:6.0f}/{u['overshoot'] * 100:.1f}/"
                 f"{u['cm_err'] * 1e3:.1f}  {dn['t_settle'] * 1e9:6.0f}/"
                 f"{dn['overshoot'] * 100:.1f}/{dn['cm_err'] * 1e3:.1f}")
    caps = {t: cap_point(c1, "ff", t) for t in TEMPS}
    gpair = pair_gm_grid()
    g0 = gpair[("typical", 27, "res_typical")][1]
    sp = [v / g0 - 1 for v in gpair.values()]
    L += ["",
          f"# gain over |vod| <= {S['ota1.swing_vpk_diff']} V at VDD 3.0 V (full cross): "
          f"{_rng((r['gain_db'] for r in gain['ota1'].values()), '{:.1f}')} dB "
          f"(ota1.gain_db_min {S['ota1.gain_db_min']:.0f})",
          f"# GBW {_rng((r['fu'] / 1e6 for r in ac['ota1'].values()), '{:.1f}')} MHz "
          f"(>= {S['ota1.gbw_mhz_min']:.0f}), PM "
          f"{_rng((r['pm'] for r in ac['ota1'].values()), '{:.1f}')} deg "
          f"(>= {S['ota1.pm_deg_min']:.0f}); open loop at {c1['cl'] - c1['cout_max']:.0f} fF "
          "+ own output cap",
          f"# settle {S['ota1.settle_pct']} % of the {S['ota1.step_vpk_diff']} V step: "
          f"{_rng((r['t_settle'] * 1e9 for r in st['ota1'].values()), '{:.1f}')} ns "
          f"(<= {S['ota1.settle_ns_max']:.0f}); slew per output "
          f"{_rng((r['sr'] / 1e6 for r in st['ota1'].values()), '{:.1f}')} V/us",
          f"# low bias (R21, ideal {LO_BIAS * c1['i_ua']:.0f} uA sink): settle "
          f"{_rng((r['t_settle'] * 1e9 for r in half.values()), '{:.1f}')} ns "
          f"(<= {S['ota1.settle_half_bias_ns_max']:.1f}); slew per output "
          f"{_rng((r['sr'] / 1e6 for r in half.values()), '{:.1f}')} V/us; gm at -50 % bias / "
          f"gm at nominal (ideal sinks) "
          f"{_rng((v[1][0] / v[0][0] for v in gmh.values()), '{:.3f}')} "
          f"(ota1.gm_half_bias_frac ASSUMED {S['ota1.gm_half_bias_frac']})",
          f"# noise 20 Hz-15 kHz input-referred: "
          f"{_rng((r['vrms'] * 1e6 for r in noise.values()), '{:.2f}')} uV rms "
          f"(ota1.noise_uvrms_max {S['ota1.noise_uvrms_max']:.0f}, ruling R11)",
          f"# CMFB +-{S['cmfb.step_mv']:.0f} mV: settle "
          f"{_rng((r['t_settle'] * 1e9 for r in (*cmu.values(), *cmd.values())), '{:.0f}')} ns,"
          f" overshoot {_rng((r['overshoot'] * 100 for r in (*cmu.values(), *cmd.values())), '{:.2f}')}"
          f" %, CM error {_rng((r['cm_err'] * 1e3 for r in (*cmu.values(), *cmd.values())), '{:.1f}')} mV",
          f"# own caps at ff: Cin {_rng((c['cin_ff'] for c in caps.values()), '{:.0f}')} fF "
          f"(ota1.cin_ff_max {S['ota1.cin_ff_max']:.0f}), Cout "
          f"{_rng((c['cout_ff'] for c in caps.values()), '{:.0f}')} fF "
          f"(ota1.cout_ff_max {S['ota1.cout_ff_max']:.0f})",
          f"# input pair gm (real bias, full cross x temps x VDD 3.0-3.6): "
          f"{min(x.min() for x in sp):+.1%} .. {max(x.max() for x in sp):+.1%} "
          f"(bias.spread_pct_max {S['bias.spread_pct_max']:.0f})",
          "", "## OTA2 (scale %g, %.0f uA bias)" % (c2["scale"], c2["i_ua"]),
          f"# gain {_rng((r['gain_db'] for r in gain['ota2'].values()), '{:.1f}')} dB "
          f"(>= {c2['gain_db_min']:.0f}); GBW "
          f"{_rng((r['fu'] / 1e6 for r in ac['ota2'].values()), '{:.1f}')} MHz "
          f"(>= {c2['gbw_mhz_min']:.0f}), PM "
          f"{_rng((r['pm'] for r in ac['ota2'].values()), '{:.1f}')} deg; settle "
          f"{c2['settle_pct']} %: {_rng((r['t_settle'] * 1e9 for r in st['ota2'].values()), '{:.1f}')}"
          f" ns (<= {c2['settle_ns_max']:.0f})"]
    open(path, "w").write("\n".join(L) + "\n")
    print("\n".join(L))

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 3, figsize=(16, 4.5))
    a = ac["ota1"][("typical", 27)]
    ax[0].semilogx(a["f"], 20 * np.log10(np.abs(a["a"])), label="|A| [dB]")
    ax[0].semilogx(a["f"], np.degrees(np.unwrap(np.angle(a["a"]))), label="phase [deg]")
    ax[0].axhline(0, color="k", lw=0.5)
    ax[0].set(title=f"OTA1 open loop, typical 27 C (GBW {a['fu'] / 1e6:.0f} MHz, "
              f"PM {a['pm']:.0f} deg)", xlabel="f [Hz]")
    ax[0].legend()
    for lab, r in (("nominal", st["ota1"][("typical", 27)]), (f"-{S['bias.i_spread_lo_pct_max']:.0f} % bias", half[("typical", 27)])):
        w = (r["t"] >= r["t0"] - 5e-9) & (r["t"] <= r["t0"] + T_HALF)
        ax[1].plot((r["t"][w] - r["t0"]) * 1e9, r["vod"][w], label=f"{lab}: {r['t_settle'] * 1e9:.1f} ns")
    ax[1].axvline(S["ota1.settle_ns_max"], color="k", ls=":")
    ax[1].axvline(S["ota1.settle_half_bias_ns_max"], color="r", ls=":")
    ax[1].set(title="SC integrator step (phi2), typical 27 C", xlabel="t - t_phi2 [ns]",
              ylabel="vod [V]")
    ax[1].legend()
    for p in (("typical", 27), ("ss", 125), ("ff", -40)):
        n = noise[p]
        ax[2].loglog(n["f"], n["vn"] * 1e9, label=f"{p[0]} {p[1]} C: {n['vrms'] * 1e6:.1f} uV")
    ax[2].set(title="input-referred noise (diff)", xlabel="f [Hz]", ylabel="nV/sqrt(Hz)")
    ax[2].legend()
    fig.tight_layout()
    fig.savefig(png, dpi=110)


if __name__ == "__main__":
    write_results()
