# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""The guitar input's second-stage ESD protection (esd.py): it must not be heard. Limits: the
PDK's own (its analog pad page) and analog/specs.yaml inbuf.*."""
import os
import sys

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ANALOG = os.path.dirname(HERE)
sys.path[:0] = [HERE, ANALOG, os.path.join(ANALOG, "sim")]
import esd  # noqa: E402
import specs  # noqa: E402
from spice import CORNERS, run  # noqa: E402

S = specs.load()
VPK = S["inbuf.guitar_vpk"]
HEAD = esd.netlist() + "\nVdd vdd 0 {vdd}\nX1 vdd 0 pad g esdin\n"


def leakage(corner, u, temp=125, vdd=3.0):
    """Current [nA] into the pad at VCM + u."""
    d = run(HEAD + f"Vin pad 0 {{vdd/2+{u}}}\n.op\n.save i(vin)\n", corner=corner, temp=temp, vdd=vdd)
    return -float(d["i(vin)"][0]) * 1e9


def harmonics(corner, temp, rs, f0, amp=VPK, vdd=3.0, n=4096):
    """THD [dB] at the gates, from the diodes' capacitance and leakage behind rs ohm; gates 1 pF."""
    d = run(HEAD + f"Vin s 0 sin({{vdd/2}} {amp} {f0})\nRs s pad {rs}\nCg g 0 1p\n"
            ".options reltol=1e-7 abstol=1e-18 vntol=1e-11 chgtol=1e-19\n"
            f".tran {1 / f0 / 2000} {2 / f0} {1 / f0} {1 / f0 / 2000}\n.save v(g)\n",
            corner=corner, temp=temp, vdd=vdd)
    t = 1 / f0 + np.arange(n) / f0 / n
    h = np.abs(np.fft.rfft(np.interp(t, d["time"], d["v(g)"])))
    return float(20 * np.log10(np.sqrt((h[2:10] ** 2).sum()) / h[1]))


def test_what_the_pdk_asks_for():
    d = run(HEAD + "Vin pad 0 0.001\nVg g 0 0\n.op\n.save i(vin)\n", corner="ff", temp=125)
    assert 0.001 / -float(d["i(vin)"][0]) > 50                    # ohm, at its lowest
    assert esd.PERIMETER > 25


@pytest.mark.parametrize("corner", CORNERS)
def test_leakage(corner):
    """Through the 1 Mohm that biases the input on the board, 1 nA is 1 mV."""
    for u in (-VPK, 0, VPK):
        i = leakage(corner, u)
        print(corner, u, f"{i:.4f} nA")
        assert abs(i) <= S["inbuf.leak_na_max"]


@pytest.mark.parametrize("corner,temp", [("typical", 27), ("ff", 125), ("ss", -40)])
def test_distortion(corner, temp):
    """10 dB below the buffer's own limit, also behind 10 kohm on the board and 100 kohm of a guitar
    with its volume turned down; at 1 kHz as the buffer's limit, and at 5 kHz."""
    for rs in (1e4, 1.1e5):
        for f in (1e3, 5e3):
            r = harmonics(corner, temp, rs, f)
            print(corner, temp, rs, f, f"THD {r:.1f} dB")
            assert r <= S["inbuf.thd_db_max"] - 10
