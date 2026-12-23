# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""Device characterization tables (gm/ID, noise, MOS cap). Tables are cached in analog/results."""
import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.dirname(__file__))
import devices
from devices import DEVICES, LS_UM, gmid_table, size_for, flicker_corner_hz, valid_ls


def test_gmid_monotonic():
    for dev in DEVICES:
        for L in valid_ls(dev):
            t = gmid_table(dev, L)
            assert t.dtype.names == ("vgs", "id_per_w", "gm_id", "gds_id", "ft", "svg_1k")
            assert np.all(np.isfinite(t["ft"])) and np.all(t["ft"] > 0), (dev, L)
            g = t["gm_id"]
            assert np.all(np.isfinite(g)) and np.all(g > 0), (dev, L)
            # falls as VGS rises (1 % slack for numerical flatness in deep weak inversion)
            assert np.all(np.diff(g) <= 0.01 * g[:-1]), (dev, L)
            assert g[0] > 2 * g[-1], (dev, L)


def test_below_lmin_skipped():
    assert 0.28 in valid_ls("nfet_03v3") and 0.28 not in valid_ls("nfet_06v0")
    assert min(valid_ls("nfet_06v0_nvt")) >= 1.8
    with pytest.raises(ValueError):
        gmid_table("nfet_06v0_nvt", 1.0)


def test_size_for_consistent():
    W = size_for("nfet_03v3", 1.0, 10.0, 50e-6)
    t = gmid_table("nfet_03v3", 1.0)
    ipw = np.exp(np.interp(-10.0, -t["gm_id"], np.log(t["id_per_w"])))
    assert W * ipw == pytest.approx(50e-6, rel=1e-9)
    assert 1 < W < 1000
    with pytest.raises(ValueError):
        size_for("nfet_03v3", 1.0, 1000.0, 50e-6)
    assert size_for("nfet_06v0_nvt", 2.0, 8.0, 100e-6) > 0


def test_nmos_flicker_higher():
    # equal W*L (40 x 2 um) and ID (50 uA, simulated ID verified within 2 %), 03v3, 1 kHz.
    # Measured margin ~2.07x (prior art 3.6x; the model's 1/f exponents differ, see devices.py).
    n = devices.svg_1k_at("nfet_03v3", 40.0, 2.0, 50e-6)
    p = devices.svg_1k_at("pfet_03v3", 40.0, 2.0, 50e-6)
    print(f"NMOS/PMOS 1 kHz noise power ratio = {n / p:.3f}")
    assert n / p >= 2.0, f"ratio {n / p:.3f} (margin {n / p - 2.0:+.3f})"


def test_flicker_corner_cross_check():
    # nvt conducts 1.35 uA/um at VGS=0, so 50 uA at W=40 is below its table: use 150 uA
    for dev, i_d in (("nfet_03v3", 50e-6), ("pfet_03v3", 50e-6), ("nfet_06v0_nvt", 150e-6)):
        c = devices.flicker_corner_check(dev, 40.0, 2.0, i_d)
        print(dev, {k: float(f"{v:.3g}") for k, v in c.items()})
        # floor vs 4kT*gamma/gm (gamma = 2/3; model gamma is higher, ~0.9-1)
        assert 0.8 < c["floor_ratio"] < 1.8, (dev, c)
        # direct 2x-floor crossing vs power-law extrapolation (dominated by flicker slope)
        assert c["fc_direct"] == pytest.approx(c["fc_fit"], rel=0.25), (dev, c)
        assert 0.7 < c["slope"] < 1.3, (dev, c)
        assert flicker_corner_hz(dev, 40.0, 2.0, i_d) == pytest.approx(c["fc_direct"], rel=0.02)


def test_id_target_checked():
    v, gm, i = devices._bias("nfet_03v3", 40.0, 2.0, 50e-6)
    assert abs(i / 50e-6 - 1) <= 0.02
    with pytest.raises(ValueError):
        devices.svg_1k_at("nfet_03v3", 40.0, 2.0, 1e-18)
    with pytest.raises(ValueError):
        devices.svg_1k_at("nfet_03v3", 40.0, 2.0, 1.0)


def test_flicker_corner_sane():
    fc = flicker_corner_hz("nfet_03v3", 20.0, 1.0, 50e-6)
    assert 1e2 < fc < 1e7, fc


def test_moscap_density():
    for vg in (1.5, 2.5, 3.3):
        d = devices.moscap_density(vg)
        assert 3.0 <= d <= 6.0, (vg, d)
