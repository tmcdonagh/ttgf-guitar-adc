# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""Plan 2 Task 13: layout of the guitar input buffer, the bypass mux and the probe buffer. DRC,
LVS, area, and the Task 9 benches on the RC-extracted netlists."""
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ANALOG = os.path.dirname(HERE)
sys.path[:0] = [HERE, ANALOG, os.path.join(ANALOG, "blocks"), os.path.join(ANALOG, "sim")]
import buf_layout  # noqa: E402
import inbuf  # noqa: E402
import ota_layout  # noqa: E402
import probebuf  # noqa: E402
import specs  # noqa: E402
import test_inbuf as TI  # noqa: E402
import test_probebuf as TP  # noqa: E402
from test_misc_layout import script  # noqa: E402

S = specs.load()
CORNERS = [("typical", 27), ("ss", 125), ("ff", -40)]


@pytest.fixture(scope="module", params=list(buf_layout.CELLS))
def cell(request):
    return request.param, buf_layout.generate(request.param)


def test_drc(cell):
    r = script("drc_block.sh", *cell[1])
    assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-1000:]


def test_lvs(cell, tmp_path):
    (tmp_path / "ref.spice").write_text(buf_layout.netlist(cell[0]))
    r = script("lvs_block.sh", *cell[1], tmp_path / "ref.spice")
    assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-1000:]


def test_area():
    a = {n: ota_layout.area_um2(*buf_layout.generate(n)) for n in buf_layout.CELLS}
    assert a["inbuf"] + a["inmux"] <= S["inbuf.area_um2_max"], a
    assert a["probebuf"] <= S["probebuf.area_um2_max"], a


def pex(name):
    return ota_layout.pex_netlist(*buf_layout.generate(name), ports=buf_layout.CELLS[name]["ports"])


@pytest.fixture(scope="module")
def inbuf_pex():
    return pex("inbuf") + "\n" + pex("inmux")


@pytest.fixture
def drawn_inbuf(inbuf_pex, monkeypatch):
    monkeypatch.setattr(inbuf, "netlist", lambda **_: inbuf_pex)


@pytest.mark.slow
@pytest.mark.parametrize("corner,temp", CORNERS)
def test_inbuf_postlayout_headroom(corner, temp, drawn_inbuf):
    """THD over the full guitar range and at half of it, VDD 3.0 V."""
    for frac, key in ((1.0, "inbuf.thd_db_max"), (0.5, "inbuf.thd_half_db_max")):
        r = TI.thd_point(corner, temp, frac * S["inbuf.guitar_vpk"])
        print(corner, temp, frac, f"THD {r['thd_db']:.1f} dB, gain {r['gain_db']:.3f} dB")
        assert r["thd_db"] <= S[key], r
        assert abs(r["gain_db"]) <= S["inbuf.gain_tol_db"], r


@pytest.mark.slow
@pytest.mark.parametrize("corner,temp", CORNERS)
def test_inbuf_postlayout_settles(corner, temp, drawn_inbuf):
    """The Cs kick settles inside the sampling window, through the drawn mux."""
    for s in (1, -1):
        r = TI.settle_point(corner, temp, s * S["inbuf.guitar_vpk"])
        print(corner, temp, s, f"{r['ts_ns']:.1f} ns, kick {r['kick'] * 1e3:.0f} mV")
        assert r["ts_ns"] <= S["inbuf.settle_ns_max"], r


@pytest.fixture
def drawn_probebuf(monkeypatch):
    txt = pex("probebuf")
    monkeypatch.setattr(probebuf, "netlist", lambda **_: txt)


@pytest.mark.parametrize("corner,temp", CORNERS)
def test_probebuf_postlayout_drive(corner, temp, drawn_probebuf):
    """Gain error, bandwidth and the load on OTA1, on and off."""
    r = TP.drive_point(corner, temp)
    off = TP.off_point(corner, temp)
    print(corner, temp, r, off)
    assert r["gain_err"] <= S["probebuf.gain_err_pct_max"] / 100, r
    assert r["f3db"] >= S["probebuf.bw_mhz_min"] * 1e6, r
    assert 0 < r["cin_ff"] <= S["probebuf.cin_on_ff_max"], r
    assert off["cin_ff"] <= S["probebuf.cin_off_ff_max"], off
    assert off["i_leak"] <= S["probebuf.off_leak_na_max"] * 1e-9, off


@pytest.mark.slow
@pytest.mark.parametrize("corner,temp", CORNERS + [("ff", 125)])
def test_inbuf_postlayout_does_not_ring(corner, temp, drawn_inbuf):
    """The snubber still damps the buffer with the wiring's resistance and capacitance."""
    v = {u: TI.peaking_db(corner, temp, u) for u in (-1.2, 0.0, 1.2)}
    print(corner, temp, v)
    assert max(v.values()) <= S["inbuf.peaking_db_max"], v
