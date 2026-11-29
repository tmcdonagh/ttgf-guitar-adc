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
    n = devices.svg_1k_at("nfet_03v3", 40.0, 2.0, 50e-6)
    p = devices.svg_1k_at("pfet_03v3", 40.0, 2.0, 50e-6)
    assert n / p >= 2.0, n / p


def test_flicker_corner_sane():
    fc = flicker_corner_hz("nfet_03v3", 20.0, 1.0, 50e-6)
    assert 1e2 < fc < 1e7, fc


def test_moscap_density():
    for vg in (1.5, 2.5, 3.3):
        d = devices.moscap_density(vg)
        assert 3.0 <= d <= 6.0, (vg, d)
