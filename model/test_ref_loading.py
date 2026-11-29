# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""Tests for the reference-loading model (model/ref_loading.py).

Plan 2 Task 3 Step 1. The loop is ours (fs = 6.144 MHz, a1 = b1 = 1/4,
int2 1/4 and 1/8, fully differential, single-ended input sampled against
VCM) at the study point Cs = 500 fF per side. Only the references are
non-ideal; HD3 is read from the bitstream spectrum of a -6 dBFS tone whose
third harmonic lands in band.
"""
import math

import pytest

from model.adc_behav import FS_MOD
from model import ref_loading as rl

T_HALF = 0.5 / FS_MOD

# A reference that recovers well within the half period (R_th x C ~ 1 ns):
# a stiff (buffered / heavy-current) source with modest decap.
FAST = dict(i_lad=30e-3, c_dec=20e-12)
# A slow one: a 30 uA ladder (R_th ~ tens of kohm) on 100 pF.
SLOW = dict(i_lad=30e-6, c_dec=100e-12)


def test_study_point():
    c = rl.Cfg()
    assert c.fs == FS_MOD
    assert c.cs1 == pytest.approx(500e-15)
    assert c.ci1 == pytest.approx(4 * c.cs1)          # a1 = b1 = 1/4
    assert c.cs2 == pytest.approx(c.cs1 / 4)
    assert c.ci2 == pytest.approx(4 * c.cs2)          # int2 input 1/4
    # int2 feedback 1/8: Cdac2 * spread = Ci2 * FS / 8
    sep = rl.Cfg(scheme="separate")
    for cfg in (c, sep):
        assert cfg.cdac2 * cfg.spread == pytest.approx(cfg.ci2 * cfg.fs_v / 8)
        assert cfg.cdac1 * cfg.spread == pytest.approx(cfg.cs1 * cfg.fs_v)


def test_fast_and_slow_are_what_they_say():
    assert 7 * rl.tau_max(rl.Cfg(**FAST)) < T_HALF
    assert rl.tau_max(rl.Cfg(**SLOW)) > 10 * T_HALF


def test_ideal_loop_matches_behavioural_scaling():
    r = rl.run(rl.Cfg(i_lad=1e3))
    assert r["hd3"] < -100
    assert r["sndr"] > 80


def test_shared_cap_fast_ref_linear():
    r = rl.run(rl.Cfg(scheme="shared", **FAST))
    assert r["hd3"] < -100, r["hd3"]


def test_shared_cap_slow_ref_distorts():
    r = rl.run(rl.Cfg(scheme="shared", **SLOW))
    assert r["hd3"] > -80, r["hd3"]


@pytest.mark.parametrize("ref", [FAST, SLOW], ids=["fast", "slow"])
def test_separate_cdac_clean(ref):
    r = rl.run(rl.Cfg(scheme="separate", **ref))
    assert r["hd3"] < -100, r["hd3"]


def test_ktc_factor():
    sep = rl.Cfg(scheme="separate")
    assert rl.ktc_factor(rl.Cfg()) == 1.0
    assert rl.ktc_factor(sep) == pytest.approx(1 + sep.cdac1 / sep.cs1)
    assert math.isclose(sep.cdac1 / sep.cs1, sep.fs_v / sep.spread)


def test_opamp_input_cm_single_ended_input():
    """A single-ended input sampled against VCM injects common-mode charge.
    Shared Cs (top plates to VREFP/VREFN) moves OTA1's input CM by about
    -u/2; the separate scheme shorts the Cs1 top plates in phi2, so the CM
    charge is zero and the input CM stays put."""
    u = 1.2
    sh = rl.opamp_cm_shift(rl.Cfg(scheme="shared"), u)
    sep = rl.opamp_cm_shift(rl.Cfg(scheme="separate"), u)
    assert sh == pytest.approx(-u / 2, rel=0.02)
    assert abs(sep) < 1e-3
