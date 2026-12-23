# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""analog/specs.yaml: every key later block tests read (Plan 2 ruling R1),
and the consistency rules docs/analog-arch.md derives the numbers from."""
import math
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(__file__))

import specs  # noqa: E402

BLOCKS = ("ota1", "ota2", "cmfb", "comparator", "switches", "clockgen",
          "bias", "refs", "inbuf", "probebuf", "loop")

# Keys named in Plan 2 Tasks 5-13 test text (ruling R1) and the Task 3 brief.
REQUIRED = """
ota1.gain_db_min ota1.gbw_mhz_min ota1.settle_pct ota1.settle_ns_max
ota1.noise_uvrms_max ota1.area_um2_max ota1.cin_ff_max ota1.cout_ff_max
ota1.i_tail_ua ota1.tail_mirror_ratio
ota1.swing_vpk_diff ota1.step_vpk_diff ota1.cl_pf ota1.pm_deg_min
ota1.settle_half_bias_pct ota1.settle_half_bias_ns_max ota2.cl_pf
cmfb.cc_ff cmfb.cs_ff cmfb.settle_pct cmfb.cm_err_mv_max
ota2.scale ota2.gain_db_min ota2.gbw_mhz_min ota2.settle_pct
ota2.settle_ns_max ota2.area_um2_max
cmfb.step_mv cmfb.settle_ns_max cmfb.overshoot_pct_max cmfb.area_um2_max
comparator.res_uv comparator.t_ns_max comparator.hyst_uv_max
comparator.area_um2_max
switches.rc_ns_max switches.vmin_v switches.vmax_v switches.area_um2_max
clockgen.nonoverlap_ns_min clockgen.nonoverlap_ns_max
clockgen.advance_ns_min clockgen.advance_ns_max clockgen.setup_ns_min
clockgen.area_um2_max clockgen.strict_frac clockgen.load_ff clockgen.edge_ns
clockgen.window_guard_ns clockgen.window_ns_min
clockgen.fb_skew_ns clockgen.modclk_delay_ns clockgen.hold_ns_min clockgen.fb_lead_ns_min
comparator.load_ff
bias.spread_pct_max bias.iref_ua bias.area_um2_max
bias.i_spread_lo_pct_max bias.i_spread_hi_pct_max
bias.fom_id_ua bias.fom_gm_id bias.fom_l_um
refs.tol_mv refs.recovery_lsb_max refs.i_ladder_ua refs.area_um2_max
inbuf.gain inbuf.gain_hi inbuf.noise_uvrms_max inbuf.thd_db_max
inbuf.area_um2_max inbuf.settle_ns_max inbuf.settle_pct inbuf.cl_ff inbuf.leak_na_max
inbuf.thd_half_db_max inbuf.guitar_vpk inbuf.gain_tol_db inbuf.loop_delta_db_max
inbuf.gain_sel_inert_db_max inbuf.avt_nat_mv_um inbuf.avt_p_mv_um inbuf.handover_sigma inbuf.thd_handover_db_max
probebuf.gain_err_pct_max probebuf.bw_mhz_min probebuf.vout_min_v probebuf.vout_max_v
probebuf.cin_on_ff_max probebuf.cin_off_ff_max probebuf.off_leak_na_max
probebuf.load_pf probebuf.load_kohm probebuf.area_um2_max
loop.cs_ff loop.ci_ff loop.cdac_ff loop.vrefp_v loop.vcm_v loop.vrefn_v
loop.fs_hz loop.sndr_db_typ_min loop.sndr_db_corner_min loop.area_um2_max
loop.clkgen_delta_db_max loop.cm_offset_mv loop.cm_offset_db_max loop.idle_tone_dbfs_max
loop.overload_in_dbfs loop.recovery_us_max loop.recovery_mean_max loop.cs2_ff loop.ci2_ff
loop.cdac2_ff loop.cp_ff loop.fs_vpk_diff loop.band_lo_hz loop.band_hi_hz
loop.rec_typ_samples loop.rec_short_samples loop.rec_clkgen_samples loop.reltol_delta_db_max
loop.clkgen_sigma_diff_db loop.cm_sigma_diff_db loop.pair_peak_tol_v loop.pair_mean_tol_v
""".split()

ANALOG_BUDGET_UM2 = 85_000      # Plan 2 global constraint


@pytest.fixture(scope="module")
def s():
    return specs.load()


def test_all_blocks_present(s):
    for b in BLOCKS:
        assert any(k.startswith(b + ".") for k in s), b
    missing = [k for k in REQUIRED if k not in s]
    assert not missing, missing
    for k, v in s.items():
        assert isinstance(v, float), (k, v)


def test_load_is_flat_dotted(s):
    assert s["loop.sndr_db_typ_min"] == 84.0
    assert s["loop.sndr_db_corner_min"] == 80.0
    assert s["loop.fs_hz"] == 6.144e6


def test_area_allocation_within_budget(s):
    areas = {k: v for k, v in s.items() if k.endswith(".area_um2_max")}
    for b in BLOCKS:
        assert f"{b}.area_um2_max" in areas, b
    assert sum(areas.values()) <= ANALOG_BUDGET_UM2


def test_ota1_settling_uses_the_real_budget(s):
    t_half = 0.5 / s["loop.fs_hz"] * 1e9
    # R21/R23: charge moves while both phases of the pair conduct; the delayed phase turns
    # on adv after the early one, so the window at the maxima is T/2 - no - 2 adv
    window = (t_half - s["clockgen.nonoverlap_ns_max"]
              - 2 * s["clockgen.advance_ns_max"] - s["comparator.t_ns_max"])
    assert s["ota1.settle_ns_max"] <= window
    assert s["ota2.settle_ns_max"] <= window
    assert s["clockgen.nonoverlap_ns_min"] <= s["clockgen.nonoverlap_ns_max"]
    assert s["clockgen.advance_ns_min"] <= s["clockgen.advance_ns_max"]
    # ruling R21: the half-bias settle limit sits a guard below the MEASURED charge-transfer
    # window (both phases of the p2 / p2d pair conducting, test_clockgen.test_phi2_window).
    # That window is T/2 - no - 2 adv; at the 50 % maxima (6 / 4 ns, 3.3 V) the formula gives
    # 67.4 ns, no more than window_ns_min (R28), so the maxima alone do not bound it: the measured window
    # is the binding check. The window cannot exceed the formula at the strict minimums.
    assert (s["ota1.settle_half_bias_ns_max"] + s["clockgen.window_guard_ns"]
            <= s["clockgen.window_ns_min"])
    assert s["clockgen.window_guard_ns"] >= 0.5
    assert (s["clockgen.window_ns_min"] <= t_half - s["clockgen.nonoverlap_ns_min"]
            - 2 * s["clockgen.advance_ns_min"])


def test_inbuf_settling_uses_the_sampling_window(s):
    """Task 9 (R21 method): inbuf.settle_ns_max sits a guard below the measured p1 / p1d
    conduction window (clockgen.window_ns_min is the minimum over both phase pairs) and
    cannot exceed the window at the strict minimums."""
    t_half = 0.5 / s["loop.fs_hz"] * 1e9
    assert (s["inbuf.settle_ns_max"] + s["clockgen.window_guard_ns"]
            <= s["clockgen.window_ns_min"])
    assert (s["inbuf.settle_ns_max"] <= t_half - s["clockgen.nonoverlap_ns_min"]
            - 2 * s["clockgen.advance_ns_min"])


def test_loop_scaling(s):
    """a1 = b1 = Cs/Ci = 1/4 (model/adc_behav.py) with a separate Cdac:
    Cdac * (VREFP - VREFN) = Cs * FS; references centred on VCM = VDD/2."""
    cs, ci, cd = s["loop.cs_ff"], s["loop.ci_ff"], s["loop.cdac_ff"]
    spread = s["loop.vrefp_v"] - s["loop.vrefn_v"]
    assert ci == pytest.approx(4 * cs)
    assert cd * spread == pytest.approx(cs * s["loop.fs_vpk_diff"])
    assert s["loop.vcm_v"] == pytest.approx(s["loop.vdd_v"] / 2)
    assert (s["loop.vrefp_v"] - s["loop.vcm_v"]
            == pytest.approx(s["loop.vcm_v"] - s["loop.vrefn_v"]))
    assert s["loop.cs2_ff"] == pytest.approx(cs / 4)
    assert s["loop.ci2_ff"] == pytest.approx(4 * s["loop.cs2_ff"])
    assert (s["loop.cdac2_ff"] * spread
            == pytest.approx(s["loop.ci2_ff"] * s["loop.fs_vpk_diff"] / 8))


def test_guitar_peak_below_overload_at_low_supply(s):
    """Decision (d): +-1.2 V peak at ua[0] stays <= -2 dBFS at the modulator
    at VDD = 3.0 V (the ladder is ratiometric, so FS scales with VDD)."""
    fs_low = s["loop.fs_vpk_diff"] * 3.0 / s["loop.vdd_v"]
    peak = s["inbuf.guitar_vpk"] * s["inbuf.gain"]
    assert 20 * math.log10(peak / fs_low) <= s["loop.overload_dbfs"]
    assert s["inbuf.gain"] <= 1.0


def _ota1_load_ff(s):
    """Per-side OTA1 load in phi2 (fF): Ci in series with the summing-node
    caps, plus int2's sampling caps, the CMFB cap, the probe buffer input and
    the OTA's own output cap (ota1.cout_ff_max, Task 6; was loop.cp_ff / 2)."""
    cs, cd, cp, ci = (s["loop.cs_ff"], s["loop.cdac_ff"], s["loop.cp_ff"],
                      s["loop.ci_ff"])
    series = ci * (cs + cd + cp) / (ci + cs + cd + cp)
    return (series + s["loop.cs2_ff"] + s["loop.cdac2_ff"] + s["cmfb.cc_ff"]
            + s["probebuf.cin_on_ff_max"] + s["ota1.cout_ff_max"])


def test_ota1_load_and_settling_consistent(s):
    cs, cd, cp, ci = (s["loop.cs_ff"], s["loop.cdac_ff"], s["loop.cp_ff"],
                      s["loop.ci_ff"])
    assert _ota1_load_ff(s) <= s["ota1.cl_pf"] * 1e3
    beta = ci / (ci + cs + cd + cp)
    tau_ns = 1e3 / (2 * math.pi * s["ota1.gbw_mhz_min"] * beta)
    t_lin = tau_ns * math.log(100 / s["ota1.settle_pct"])
    t_slew = s["ota1.step_vpk_diff"] / 2 / s["ota1.slew_vus_min"] * 1e3
    assert t_lin + t_slew <= s["ota1.settle_ns_max"]
    # the worst step: (|u| at the overload onset + FS) x a1 = 1/4
    fs = s["loop.fs_vpk_diff"]
    step = (fs * 10 ** (s["loop.overload_dbfs"] / 20) + fs) / 4
    assert s["ota1.step_vpk_diff"] >= step - 0.01
    # the slew current fits the tail: each output gets I_tail/2 (R12)
    assert s["ota1.slew_vus_min"] * s["ota1.cl_pf"] <= s["ota1.i_tail_ua"] / 2


def test_ota1_half_bias_settling_consistent(s):
    """Review focus 4 / ruling R21: at the bias block's low limit (-bias.i_spread_lo_pct_max
    = -45 %) OTA1 still settles to settle_half_bias_pct within settle_half_bias_ns_max (the
    measured window minus a guard), slewing at lo x I_tail / 2 / CL per output (R12) with gm
    at gm_half_bias_frac (ASSUMED at -50 %) scaled to lo by gm ~ I^0.75 (its comment)."""
    assert s["ota1.settle_half_bias_ns_max"] <= (
        s["clockgen.window_ns_min"] - s["clockgen.window_guard_ns"])
    lo = 1 - s["bias.i_spread_lo_pct_max"] / 100
    cs, cd, cp, ci = (s["loop.cs_ff"], s["loop.cdac_ff"], s["loop.cp_ff"],
                      s["loop.ci_ff"])
    beta = ci / (ci + cs + cd + cp)
    tau_ns = 1e3 / (2 * math.pi * s["ota1.gbw_mhz_min"]
                    * s["ota1.gm_half_bias_frac"] * (lo / 0.5) ** 0.75 * beta)
    sr_half = lo * s["ota1.i_tail_ua"] / 2 / s["ota1.cl_pf"]     # V/us
    t_slew = s["ota1.step_vpk_diff"] / 2 / sr_half * 1e3
    t = tau_ns * math.log(100 / s["ota1.settle_half_bias_pct"]) + t_slew
    assert t <= s["ota1.settle_half_bias_ns_max"]


def test_vcm_supply_rejection_consistent(s):
    """VDPWR noise reaches VCM through the ladder (/2) and the RC formed by
    the ladder Thevenin + pad R with the mandatory external cap."""
    r_lad = s["loop.vdd_v"] / (s["refs.i_ladder_ua"] * 1e-6)
    r = r_lad / 4 + s["refs.vcm_pad_r_ohm"]          # mid tap: R/2 || R/2
    fp = 1 / (2 * math.pi * r * s["refs.vcm_ext_uf_min"] * 1e-6)
    psrr = 20 * math.log10(2 * math.hypot(1, 1000 / fp))
    assert psrr >= s["refs.vcm_psrr_db_min"]


def test_ota2_settling_consistent(s):
    cs2, cd2, ci2 = s["loop.cs2_ff"], s["loop.cdac2_ff"], s["loop.ci2_ff"]
    cp2 = s["loop.cp_ff"] * s["ota2.scale"]
    beta = ci2 / (ci2 + cs2 + cd2 + cp2)
    tau_ns = 1e3 / (2 * math.pi * s["ota2.gbw_mhz_min"] * beta)
    assert tau_ns * math.log(100 / s["ota2.settle_pct"]) <= s["ota2.settle_ns_max"]
    assert s["bias.i_ota2_ua"] == pytest.approx(
        s["bias.i_ota1_ua"] * s["ota2.scale"])
    assert s["bias.i_ota1_ua"] * s["ota1.tail_mirror_ratio"] == s["ota1.i_tail_ua"]
