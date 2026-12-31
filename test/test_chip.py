# SPDX-License-Identifier: Apache-2.0
"""Chip-level tests against the real mixed-signal top (src/project.v) compiled
with codec_core and the behavioural adc_analog (-DSIM_ANALOG)."""
import os
import sys

import cocotb
import numpy as np
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles, RisingEdge
from cocotb.utils import get_sim_time

from i2s_master import I2SMaster
import vectors as V

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from model.analysis import snr_db_pcm  # noqa: E402

FS = 48000
FRAME = 512
OSR = 128


def to_int16(words):
    return np.array(words, dtype=np.uint16).view(np.int16)


def left_words(m, start, n):
    return [m.rx_frames[i][0] for i in range(start, start + n)]


@cocotb.test()
async def test_i2s_matches_decimator_bit_exact(dut):
    """(a) Drive a -6 dBFS sine into u_analog.vin, capture the uo[3] raw
    bitstream on mod_clk, and verify the I2S output matches model/decimator.py
    bit for bit after the I2S lock startup transient."""
    cocotb.start_soon(Clock(dut.clk, 40.69, unit="ns").start())
    dut.rst_n.value = 0
    dut.cfg_ext.value = 0
    dut.ext.value = 0
    dut.sel_ext.value = 0
    dut.probe_en.value = 0
    dut.u_top.u_analog.vin.value = 0.0

    m = I2SMaster(dut)
    m.start()
    await ClockCycles(dut.clk, FRAME)
    while m.cnt != 219:              # any phase works: test_every_sample_is_sent_once
        await RisingEdge(dut.clk)

    settle = 16
    n_eval = 512
    f0 = FS * 11 / n_eval
    w = 2.0 * np.pi * f0 / (FS * OSR)
    raw_bits, start_bit = [], []

    async def decimator_start():
        await RisingEdge(dut.u_top.u_core.aligned)
        start_bit.append(len(raw_bits))

    async def capture_and_drive():
        k = 0
        while True:
            await RisingEdge(dut.mod_clk)
            b = dut.raw.value
            assert b.is_resolvable, f"X on uo[3] at bit {k}"
            raw_bits.append(int(b))
            dut.u_top.u_analog.vin.value = float(0.5 * np.sin(w * k))
            k += 1

    f_rst = len(m.rx_frames)
    dut.rst_n.value = 1
    cocotb.start_soon(decimator_start())
    cap_task = cocotb.start_soon(capture_and_drive())

    need_frames = settle + n_eval + 12
    while len(m.rx_frames) < f_rst + need_frames or len(raw_bits) < need_frames * OSR:
        await ClockCycles(dut.clk, FRAME)
    cap_task.cancel()

    matched_lag = None
    for first in (0, 1):     # the bit at the decimator's first mod_ce: before or after its start
        bits = raw_bits[start_bit[0] + first :]
        want = V.golden_decim(np.array(bits[: len(bits) // OSR * OSR], dtype=np.uint8))
        for lag in range(1, 8):
            got = to_int16(left_words(m, f_rst + lag + settle, n_eval))
            if matched_lag is None and np.array_equal(got, want[settle : settle + n_eval]):
                matched_lag = lag
        if matched_lag is not None:
            break

    assert matched_lag is not None, (
        f"I2S output did not match decimate(uo[3]) at any frame lag 1..7; "
        f"want[{settle}:{settle+8}]={want[settle:settle+8]}, "
        f"rx={to_int16(left_words(m, f_rst + 2 + settle, 8))}"
    )

    start = f_rst + matched_lag + settle
    assert all(l == r for l, r in m.rx_frames[start : start + n_eval]), (
        "mono left and right I2S slots differ"
    )
    got = to_int16(left_words(m, start, n_eval))
    snr = snr_db_pcm(got.astype(np.float64), f0, FS)
    dut._log.info(
        f"chip loop -> I2S: {n_eval} samples bit-exact with decimate(uo[3]) "
        f"(lag={matched_lag} frames), SNR {snr:.2f} dB"
    )
    assert snr >= 90.0, f"SNR {snr:.2f} dB < 90 dB"


@cocotb.test()
async def test_dc_half_scale(dut):
    """(b) +0.5 full-scale DC gives a positive I2S sample near +16384;
    -0.5 full-scale DC gives a negative I2S sample near -16384."""
    cocotb.start_soon(Clock(dut.clk, 40.69, unit="ns").start())
    dut.rst_n.value = 0
    dut.cfg_ext.value = 0
    dut.u_top.u_analog.vin.value = 0.5

    m = I2SMaster(dut)
    m.start()
    await ClockCycles(dut.clk, FRAME + 7)
    dut.rst_n.value = 1

    f0 = len(m.rx_frames)
    while len(m.rx_frames) < f0 + 48:
        await ClockCycles(dut.clk, FRAME)
    pos = to_int16(left_words(m, f0 + 32, 16))
    pos_mean = float(pos.mean())
    dut._log.info(f"+0.5 FS DC -> I2S mean {pos_mean:.1f}, min {pos.min()}, max {pos.max()}")
    assert np.all(pos > 0), f"expected positive samples for +0.5 FS, got {pos}"
    assert abs(pos_mean - 16384.0) < 250.0, f"+0.5 FS mean {pos_mean:.1f} far from +16384"

    dut.u_top.u_analog.vin.value = -0.5
    f1 = len(m.rx_frames)
    while len(m.rx_frames) < f1 + 48:
        await ClockCycles(dut.clk, FRAME)
    neg = to_int16(left_words(m, f1 + 32, 16))
    neg_mean = float(neg.mean())
    dut._log.info(f"-0.5 FS DC -> I2S mean {neg_mean:.1f}, min {neg.min()}, max {neg.max()}")
    assert np.all(neg < 0), f"expected negative samples for -0.5 FS, got {neg}"
    assert abs(neg_mean + 16384.0) < 250.0, f"-0.5 FS mean {neg_mean:.1f} far from -16384"


@cocotb.test()
async def test_unused_outputs_zero(dut):
    """(c) uo[2], uo[6], uo[7], uio_out and uio_oe stay 0 through reset and
    active conversion while spare/config inputs toggle."""
    cocotb.start_soon(Clock(dut.clk, 40.69, unit="ns").start())
    dut.rst_n.value = 0
    dut.cfg_ext.value = 0
    dut.u_top.u_analog.vin.value = 0.25

    m = I2SMaster(dut)
    m.start()

    def check_ties(cycle):
        uo = dut.uo.value
        assert uo.is_resolvable, f"X/Z on uo_out at cycle {cycle}: {uo}"
        uo_i = int(uo)
        assert (uo_i >> 2) & 1 == 0, f"uo[2] != 0 at cycle {cycle}"
        assert (uo_i >> 6) & 1 == 0, f"uo[6] != 0 at cycle {cycle}"
        assert (uo_i >> 7) & 1 == 0, f"uo[7] != 0 at cycle {cycle}"
        assert dut.uio_out.value.is_resolvable and int(dut.uio_out.value) == 0, (
            f"uio_out != 0 at cycle {cycle}: {dut.uio_out.value}"
        )
        assert dut.uio_oe.value.is_resolvable and int(dut.uio_oe.value) == 0, (
            f"uio_oe != 0 at cycle {cycle}: {dut.uio_oe.value}"
        )

    for i in range(64):
        await RisingEdge(dut.clk)
        check_ties(i)

    dut.rst_n.value = 1
    for i in range(8 * FRAME):
        await RisingEdge(dut.clk)
        dut.sdin.value = (i >> 2) & 1
        dut.ext.value = (i >> 3) & 1
        dut.sel_ext.value = (i >> 5) & 1
        dut.probe_en.value = (i >> 6) & 1
        dut.ui7.value = (i >> 4) & 1
        check_ties(64 + i)

    assert len(m.rx_frames) >= 6, "I2S stream did not run"


@cocotb.test()
async def test_reset_holds_mod_clk_low_and_recovers(dut):
    """(d) While rst_n is low mod_clk stays low; after rst_n rises mod_clk
    toggles at clk/4 and the I2S output becomes valid."""
    cocotb.start_soon(Clock(dut.clk, 40.69, unit="ns").start())
    dut.rst_n.value = 0
    dut.cfg_ext.value = 0
    dut.u_top.u_analog.vin.value = 0.5

    m = I2SMaster(dut)
    m.start()

    for i in range(128):
        await RisingEdge(dut.clk)
        assert dut.mod_clk.value.is_resolvable and int(dut.mod_clk.value) == 0, (
            f"mod_clk not low in initial reset at clk {i}"
        )

    dut.rst_n.value = 1
    await ClockCycles(dut.clk, 4)     # the reset synchronizer
    seen = []
    for _ in range(32):
        await RisingEdge(dut.clk)
        assert dut.mod_clk.value.is_resolvable
        seen.append(int(dut.mod_clk.value))
    assert sum(seen) == 16, f"mod_clk duty/toggling wrong after reset: {seen}"

    f0 = len(m.rx_frames)
    while len(m.rx_frames) < f0 + 40:
        await ClockCycles(dut.clk, FRAME)
    settled = to_int16(left_words(m, f0 + 32, 8))
    assert np.all(np.abs(settled.astype(np.float64) - 16384.0) < 300.0), (
        f"post-reset output not valid: {settled}"
    )

    # Assert reset mid-run while mod_clk is high and verify it drops and stays low
    while int(dut.mod_clk.value) == 0:
        await RisingEdge(dut.clk)
    dut.rst_n.value = 0
    for i in range(64):
        await RisingEdge(dut.clk)
        assert dut.mod_clk.value.is_resolvable and int(dut.mod_clk.value) == 0, (
            f"mod_clk not held low during mid-run reset at clk {i}"
        )

    dut.rst_n.value = 1
    f1 = len(m.rx_frames)
    while len(m.rx_frames) < f1 + 40:
        await ClockCycles(dut.clk, FRAME)
    recovered = to_int16(left_words(m, f1 + 32, 8))
    assert np.all(np.abs(recovered.astype(np.float64) - 16384.0) < 300.0), (
        f"output did not recover after second reset: {recovered}"
    )


@cocotb.test()
async def test_every_sample_is_sent_once(dut):
    """Whatever the phase of the running I2S master when reset ends: exactly one new decimator
    sample between two pick-ups, and none near a pick-up."""
    cocotb.start_soon(Clock(dut.clk, 40.69, unit="ns").start())
    dut.rst_n.value = 0
    dut.cfg_ext.value = 0
    dut.u_top.u_analog.vin.value = 0.3
    m = I2SMaster(dut)
    m.start()
    core = dut.u_top.u_core
    log = []

    async def watch(sig, tag):
        while True:
            await RisingEdge(sig)
            log.append((get_sim_time("ns") / 40.69, tag))

    cocotb.start_soon(watch(core.adc_valid, "sample"))
    cocotb.start_soon(watch(core.frame_start, "send"))
    bad, near = [], 512.0
    gates = os.environ.get("GATES") == "1"       # slow: only a few phases
    for phase in (0, 212, 219, 226, 384) if gates else sorted({*range(0, 512, 16), *range(200, 240)}):
        dut.rst_n.value = 0
        await ClockCycles(dut.clk, 8)
        while m.cnt != phase:
            await RisingEdge(dut.clk)
        dut.rst_n.value = 1
        await ClockCycles(dut.clk, 6 * FRAME)
        log.clear()
        await ClockCycles(dut.clk, 24 * FRAME)
        ev = list(log)
        assert len(ev) > 40, (phase, len(ev))
        if any(a[1] == b[1] for a, b in zip(ev, ev[1:])):
            bad.append(phase)
        near = min([near, *(b[0] - a[0] for a, b in zip(ev, ev[1:]))])
    dut._log.info(f"slips at phases {bad}; closest sample to a pick-up: {near:.0f} clk")
    assert not bad, bad
    assert near > 100, near


@cocotb.test()
async def test_debug_pins_are_quiet(dut):
    """Normal use, ui[2] = 0: no edge at all on uo[1] and uo[3], while the loop runs and the I2S
    output carries the signal. The two pins would switch just before the input sample."""
    cocotb.start_soon(Clock(dut.clk, 40.69, unit="ns").start())
    dut.rst_n.value = 0
    dut.dbg.value = 0
    dut.cfg_ext.value = 0
    m = I2SMaster(dut)
    m.start()
    await ClockCycles(dut.clk, FRAME)
    dut.rst_n.value = 1
    await ClockCycles(dut.clk, 16)
    edges = {"fb": 0, "raw": 0}

    async def count(name):
        while True:
            await getattr(dut, name).value_change
            edges[name] += 1

    tasks = [cocotb.start_soon(count(n)) for n in edges]
    bits, n = [], 400
    for k in range(n * OSR):
        await RisingEdge(dut.mod_clk)
        dut.u_top.u_analog.vin.value = float(0.5 * np.sin(2 * np.pi * 11 / 256 * k / OSR))
        bits.append(int(dut.u_top.u_core.adc_fb.value))
        assert int(dut.fb.value) == 0 and int(dut.raw.value) == 0
    for t in tasks:
        t.cancel()
    assert edges == {"fb": 0, "raw": 0}
    assert 0.3 < np.mean(bits) < 0.7 and np.abs(np.diff(bits)).sum() > n
    got = to_int16(left_words(m, len(m.rx_frames) - 257, 256)).astype(float)
    assert snr_db_pcm(got, FS * 11 / 256, FS) > 60
    dut.dbg.value = 1
