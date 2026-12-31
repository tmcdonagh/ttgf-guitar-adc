# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""staircase.py finds distortion that is there, and none that is not."""
import os
import sys

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import staircase as S  # noqa: E402


def fake(h2=0.0, h3=0.0, noise=0.0):
    """Integrator output of an ideal loop whose input path adds h2, h3 (relative to the sine)."""
    rng, o, x, b = np.random.default_rng(1), [], 0.0, []
    for q in (0, *S.LEVELS):
        u = q + h2 * (2 * q * q - 1) + h3 * (4 * q ** 3 - 3 * q)
        for _ in range(S.BITS):
            bit = x > 0.03 * rng.normal()
            o.append(x + noise * rng.normal())
            b.append(bit)
            x += 0.25 * (0.5 * u - (1 if bit else -1))
    return dict(o=np.array(o), b=np.array(b))


def test_sees_the_harmonics():
    s = S.summary(fake(h2=1e-4, h3=5e-5))
    assert s["hd"][0] == pytest.approx(-80, abs=0.3)
    assert s["hd"][1] == pytest.approx(-86, abs=0.5)
    assert s["hd"][2] < -120


def test_perfect_loop_is_at_the_floor():
    s = S.summary(fake(noise=1e-6))
    assert s["sum"] < -90 and s["sum"] < s["floor"] + 6
    assert s["gain"] == pytest.approx(-0.5, rel=1e-4)


def test_mismatch_touches_every_transistor_once():
    txt = S.T.analog_top.netlist("sim")
    a, b = S.mismatch(txt, 1), S.mismatch(txt, 1)
    assert a == b != S.mismatch(txt, 2)
    assert a.count("Vmm_") > 150


def test_decks_build():
    txt = S.T.analog_top.netlist("sim")
    base = S.deck(txt, "ss", 125, 3.0, {})
    late = S.deck(txt, "ss", 125, 3.0, {"late": "8"})
    assert base != late and "Rkt ua0 gs 0.001" in base
    pins = S.deck(txt, "ss", 125, 3.0, {"load": "0.25", "pins": "15", "rs": "1e4"})
    for part in ("Cuo1 uo1 0 15.0p", "Rkt ua0 gs 10000", "Cfbt fbt gti 270f", "Xraw fbq raw"):
        assert part in pins
    fix = S.deck(txt, "typical", 27, 3.3, {"load": "0.25", "pins": "15", "fix": "40.7"})
    assert "Xraw prq raw" in fix and "Cfbt fbt gti 20f" in fix and "Cuo1" not in fix
    t = [float(ln.split()[5]) for ln in fix.splitlines() if ln.startswith("Vsclk")]
    assert t[1] - t[0] == pytest.approx(40.7e-9, abs=1e-12)
    with pytest.raises(ValueError):
        S.run("typical", 27, 3.3, {"pins": "15"})
    for corner in ("fs", "sf"):                            # both failed on 2026-12-30: no values
        S.deck(txt, corner, 27, 3.3, {})


def test_results_survive_to_the_table(tmp_path, monkeypatch):
    """From the end of the simulation to the report, in an empty cache: on 2026-12-29 four runs of
    22 hours were lost because the folder for their results did not exist."""
    z = fake(h2=1e-4)
    n = len(z["o"])
    t = np.r_[0, (S.T.HOLD + np.arange(n)) * S.TB.T]
    out = {k: np.zeros(n + 1) for k in S.T.bench.VECS}
    out |= {"time": t, "v(bit)": 3.3 * np.r_[0, z["b"]], "v(xa.o1p)": np.r_[0, z["o"]]}
    calls = []
    monkeypatch.setattr(S.T.spice, "run_ctl", lambda *a, **k: calls.append(1) or out)
    monkeypatch.setattr(S, "drawn", lambda: S.T.analog_top.netlist("sim"))
    monkeypatch.setattr(S, "CACHE", str(tmp_path / "not" / "there"))
    monkeypatch.setattr(S, "RESULTS", str(tmp_path / "staircase.txt"))
    for _ in range(2):
        z2 = S.run("typical", 27, 3.3, {"mc": "1"})
    assert len(calls) == 1                                   # the second one from the cache
    assert S.summary(z2)["hd"][0] == pytest.approx(-80, abs=0.3)
    S.report()
    assert "typical_27_3.3_mc=1" in (tmp_path / "staircase.txt").read_text()


def test_top_loop_makes_its_folder(tmp_path, monkeypatch):
    T = S.T
    n = T.TB.n_bits(64, T.LEAD)
    out = {k: np.zeros(n) for k in T.bench.VECS} | {"time": (T.HOLD + np.arange(n)) * T.TB.T}
    monkeypatch.setattr(T.spice, "run_ctl", lambda *a, **k: out)
    monkeypatch.setattr(T.TB, "CACHE_DIR", str(tmp_path / "not" / "there"))
    bits, *_ = T.run(T.analog_top.netlist("sim"), "typical", 27, 3.3, 1, 64)
    assert len(bits) == n


def test_top_loop_single_run_keeps_the_table(tmp_path, monkeypatch):
    """The queue starts one corner per command: only the call without arguments writes the table."""
    T, table = S.T, tmp_path / "top_loop.txt"
    n = T.TB.n_bits(64, T.LEAD)
    out = {k: np.zeros(n) for k in T.bench.VECS} | {"time": (T.HOLD + np.arange(n)) * T.TB.T}
    out["v(bit)"] = 3.3 * np.random.default_rng(0).integers(0, 2, n)
    calls = []
    monkeypatch.setattr(T.spice, "run_ctl", lambda *a, **k: calls.append(1) or out)
    monkeypatch.setattr(S, "drawn", lambda: T.analog_top.netlist("sim"))
    monkeypatch.setattr(T.TB, "CACHE_DIR", str(tmp_path / "not" / "there"))
    monkeypatch.setattr(T, "RESULTS", str(table))
    for run in T.RUNS:
        monkeypatch.setattr(sys, "argv", ["top_loop.py", ",".join(map(str, run))])
        T.main()
    assert not table.exists()
    monkeypatch.setattr(sys, "argv", ["top_loop.py"])
    T.main()                                                 # everything from the cache
    assert len(calls) == len(T.RUNS)
    rows = [ln for ln in table.read_text().splitlines() if ln.startswith(("typical", "ff", "ss"))]
    assert len(rows) == len(T.RUNS)


def test_powerup_reports(tmp_path, monkeypatch):
    import powerup as P
    monkeypatch.setattr(P.staircase, "drawn", lambda: S.T.analog_top.netlist("sim"))
    monkeypatch.setattr(P.staircase, "CACHE", str(tmp_path))
    dead = {k: np.zeros(2) for k in S.T.bench.VECS} | {"time": np.array([0, 1.0])}
    monkeypatch.setattr(S.T.spice, "run_ctl", lambda *a, **k: dead)
    assert "DOES NOT START" in P.run("typical", 27, 3.3, True)
