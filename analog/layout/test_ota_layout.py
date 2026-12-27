# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""Plan 2 Task 11: layout of OTA1 / OTA2. DRC, LVS against analog/blocks/ota.py, area, the
matching pattern (from the placement table the generator draws), and Task 6's settling and
GBW / PM testbenches on the RC-extracted netlist with the same limits."""
import os
import subprocess
import sys
from collections import Counter, defaultdict

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ANALOG = os.path.dirname(HERE)
REPO = os.path.dirname(ANALOG)
sys.path[:0] = [HERE, ANALOG, os.path.join(ANALOG, "blocks"), os.path.join(ANALOG, "sim")]
import cmfb  # noqa: E402
import cmfb_layout  # noqa: E402
import ota  # noqa: E402
import momcap  # noqa: E402
import ota_layout  # noqa: E402
import specs  # noqa: E402
import test_ota as T  # noqa: E402

S = specs.load()
SCALES = {"ota1": 1.0, "ota2": S["ota2.scale"]}
CHOP = {1.0: True, S["ota2.scale"]: False}         # only OTA1 is chopped
WHICH = pytest.mark.parametrize("which", list(SCALES))


@pytest.fixture(scope="module")
def gds():
    return {k: ota_layout.generate(v) for k, v in SCALES.items()}


def drawn(scale):
    """The schematic netlist of what ota_layout.py draws."""
    return ota.netlist(scale, chop=CHOP[scale])


def pex(which, files):
    """The extracted netlist as test_ota.py calls it: OTA1 with its choppers parked."""
    if not CHOP[SCALES[which]]:
        return ota_layout.pex_netlist(*files)
    return ota.still(ota_layout.pex_netlist(*files, ports=ota.PORTS + ota.CHOP_PORTS))


def script(name, *args):
    return subprocess.run([os.path.join(REPO, "scripts", name), *map(str, args)],
                          capture_output=True, text=True, timeout=1800)


def units(scale):
    """Device -> (w, l, m) from the schematic netlist."""
    out = {}
    for ln in drawn(scale).splitlines():
        if ln.startswith("X"):
            f = dict(t.split("=") for t in ln.split() if "=" in t)
            out[ln.split()[0]] = int(f["m"])
    return out


def places(scale):
    """Device -> [(block, row, column)]."""
    at = defaultdict(list)
    for block, b in ota_layout._blocks(scale, CHOP[scale]).items():
        for r, row in enumerate(b.rows):
            for c, dev in enumerate(row):
                if dev:
                    at[dev.rstrip("~")].append((block, r, c))
    return at


@WHICH
def test_placement_has_every_unit(which):
    k = SCALES[which]
    assert {d: len(v) for d, v in places(k).items()} == units(k)


def test_matched_devices_are_common_centroid():
    """OTA1: the input pair, the two sinks and the two top sources share a centroid."""
    at = places(1.0)
    for a, b in (("XP1", "XP2"), ("XN1", "XN2"), ("XP5a", "XP6a"), ("XP5b", "XP6b")):
        assert {p[0] for p in at[a]} == {p[0] for p in at[b]}
        for i in (1, 2):
            assert sum(p[i] for p in at[a]) / len(at[a]) == pytest.approx(
                sum(p[i] for p in at[b]) / len(at[b])), (a, b)


def test_mirrored_sources_are_interdigitated():
    """OTA1: both devices of a matched set appear in every row of their block."""
    pl = ota_layout.placement(1.0)
    for block, devs in (("sinks", ("XN1", "XN2")), ("psrc", ("XPD", "XPT"))):
        for row in pl[block]:
            n = Counter(row)
            assert all(n[d] >= 2 for d in devs), (block, row)


@WHICH
def test_drc(which, gds):
    r = script("drc_block.sh", *gds[which])
    assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-1000:]


@WHICH
def test_lvs(which, gds, tmp_path):
    ref = tmp_path / "ref.spice"
    ref.write_text(drawn(SCALES[which]))
    r = script("lvs_block.sh", *gds[which], ref)
    assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-1000:]


@pytest.mark.parametrize("old,new", [("m=48", "m=46"), ("XN3 outn vcn e1", "XN3 outn vcn e2"),
                                     ("XCF1 e1 cha", "XCF1 e1 chb")])
def test_lvs_rejects_a_wrong_size_or_wire(old, new, gds, tmp_path):
    txt = drawn(1.0)
    assert txt.count(old) == 1
    (tmp_path / "bad.spice").write_text(txt.replace(old, new))
    r = script("lvs_block.sh", *gds["ota1"], tmp_path / "bad.spice")
    assert r.returncode == 1 and "LVS FAIL" in r.stdout, r.stdout[-2000:]


@WHICH
def test_area(which, gds):
    assert ota_layout.area_um2(*gds[which]) <= S[f"{which}.area_um2_max"]


def tb_open(cfg, analysis, drive="in", half=False):
    """test_ota._tb_open without its 1 GH / 1 F bias elements. On an extracted netlist ngspice
    finds the DC point by a transient, in which those never settle (inputs stuck at 0 V). Here
    a second, identical OTA in unity feedback makes the input bias voltages instead."""
    cl = cfg["cl"] - cfg["cout_max"]
    L = T._head(cfg, half) + [
        "Xo vdd 0 inp inn outp outn ctl ib ota_fc", T.IDEAL_CMFB,
        "Eibr ibr 0 ib 0 1", "Xr vdd 0 rn rp rp rn ctlr ibr ota_fc",
        "Bcmr ctlr 0 v=v(ibr)+0.5*(v(rp)+v(rn))-v(vcm)", f"Crp rp 0 {cl}f", f"Crn rn 0 {cl}f",
        "Vac vac 0 dc 0 ac 1"]
    a = 0.5 if drive == "in" else 0
    L += [f"Einp xip 0 vol='v(rn)+{a}*v(vac)'", "Vsip xip inp 0",
          f"Einn inn 0 vol='v(rp)-{a}*v(vac)'"]
    if drive == "in":
        L += [f"Clp outp 0 {cl}f", f"Cln outn 0 {cl}f"]
    else:
        L += ["Iop 0 xop dc 0 ac 1u", "Vsop xop outp 0", "Ion outn 0 dc 0 ac 1u"]
    return "\n".join(L + [analysis]) + "\n"


def op_point(cfg, corner, temp):
    n = ("inp", "inn", "outp", "outn", "ctl", "ib")
    d = T.run(tb_open(cfg, ".op\n.save " + " ".join(f"v({x})" for x in n)), corner=corner, temp=temp)
    return {x: float(d[f"v({x})"][0]) for x in n}


def test_replica_bench_agrees_with_task_6(monkeypatch):
    """On the schematic, where both benches bias correctly."""
    cfg = T._cfg("ota1")
    a, ca = T.ac_point(cfg, "typical", 27), T.cap_point(cfg, "typical", 27)
    monkeypatch.setattr(T, "_tb_open", tb_open)
    b, cb = T.ac_point(cfg, "typical", 27), T.cap_point(cfg, "typical", 27)
    assert b["fu"] == pytest.approx(a["fu"], rel=0.01) and b["pm"] == pytest.approx(a["pm"], abs=0.5)
    assert b["a0_db"] == pytest.approx(a["a0_db"], abs=0.2)
    assert cb["cin_ff"] == pytest.approx(ca["cin_ff"], rel=0.02)
    assert cb["cout_ff"] == pytest.approx(ca["cout_ff"], rel=0.02)


@pytest.fixture(scope="module")
def postlayout(gds):
    """Task 6's testbenches with ota.netlist() replaced by the extracted netlist."""
    by_scale = {SCALES[k]: pex(k, g) for k, g in gds.items()}
    mp = pytest.MonkeyPatch()
    mp.setattr(ota, "netlist", lambda scale=1.0, chop=False: by_scale[scale])
    mp.setattr(T, "_tb_open", tb_open)
    yield
    mp.undo()


# ---------------------------------------------------------------- SC CMFB
@pytest.fixture(scope="module")
def cmfb_gds():
    return {k: cmfb_layout.generate(v) for k, v in SCALES.items()}


@WHICH
def test_cmfb_drc_lvs(which, cmfb_gds, tmp_path):
    r = script("drc_block.sh", *cmfb_gds[which])
    assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-1000:]
    ref = tmp_path / "ref.spice"
    ref.write_text(cmfb_layout.netlist(SCALES[which]))
    r = script("lvs_block.sh", *cmfb_gds[which], ref)
    assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-1000:]


def test_cmfb_area(cmfb_gds):
    assert sum(ota_layout.area_um2(*g) for g in cmfb_gds.values()) <= S["cmfb.area_um2_max"]


@WHICH
def test_cmfb_caps(which, cmfb_gds):
    """Extracted Cc and Cs within 5 %, and the p and n sides within 1 % of each other."""
    c, k = momcap.extract(*cmfb_gds[which]), SCALES[which]
    at = lambda a, b: c[frozenset((a, b))]  # noqa: E731
    cs = [v for p, v in c.items() if 0.8 < v / (S["cmfb.cs_ff"] * k) < 1.2 and "ctl" not in p]
    assert len(cs) == 2, c
    assert cs[0] == pytest.approx(cs[1], rel=0.01)
    assert cs[0] == pytest.approx(S["cmfb.cs_ff"] * k, rel=0.05)
    assert at("outp", "ctl") == pytest.approx(at("outn", "ctl"), rel=0.01)
    assert at("outp", "ctl") == pytest.approx(S["cmfb.cc_ff"] * k, rel=0.05)


@pytest.mark.slow
@pytest.mark.parametrize("dv", [0.2, -0.2])
@WHICH
def test_postlayout_cm_step(which, dv, postlayout, cmfb_gds, monkeypatch):
    """Task 6's CM step with the OTA and the CMFB both extracted."""
    txt = ota_layout.pex_netlist(*cmfb_gds[which], ports=cmfb.PORTS)
    monkeypatch.setattr(cmfb, "netlist", lambda cc, cs: txt)
    r = T.cm_step_point(T._cfg(which), "typical", 27, dv)
    assert r["t_settle"] * 1e9 <= S["cmfb.settle_ns_max"]
    assert r["overshoot"] * 100 <= S["cmfb.overshoot_pct_max"]
    assert r["cm_err"] * 1e3 <= S["cmfb.cm_err_mv_max"], r["cm_err"]


POINTS = pytest.mark.parametrize("corner,temp", [("typical", 27), ("ss", 125)])


@POINTS
@WHICH
def test_postlayout_operating_point(which, corner, temp, postlayout):
    """Guards the other post-layout tests: a netlist that did not bias must not pass them."""
    v = op_point(T._cfg(which), corner, temp)
    for n in ("inp", "inn", "outp", "outn"):
        assert v[n] == pytest.approx(S["loop.vcm_v"], abs=0.05), v
    assert v["ctl"] == pytest.approx(v["ib"], abs=0.05), v


@POINTS
@WHICH
def test_postlayout_settle(which, corner, temp, postlayout):
    r = T.settle_point(T._cfg(which), corner, temp)
    assert 0 < r["t_settle"] * 1e9 <= S[f"{which}.settle_ns_max"]
    assert r["final"] == pytest.approx(S["ota1.swing_vpk_diff"], rel=0.02)
    assert abs(r["cm"][-1] - S["loop.vcm_v"]) <= S["cmfb.cm_err_mv_max"] * 1e-3


@POINTS
@WHICH
def test_postlayout_gbw_pm(which, corner, temp, postlayout):
    r = T.ac_point(T._cfg(which), corner, temp)
    assert r["fu"] / 1e6 >= S[f"{which}.gbw_mhz_min"]
    assert r["pm"] >= S["ota1.pm_deg_min"]


# ---------------------------------------------------------------- results
CI_STRAY_FF = 182      # analog/results/momcap.txt: the Ci array's stray on each OTA1 input


def report():
    """Write analog/results/ota_layout.txt: schematic vs extracted layout."""
    sch = {k: ota.still(drawn(k)) if CHOP[k] else drawn(k) for k in SCALES.values()}
    g = {k: ota_layout.generate(k) for k in SCALES.values()}
    lay = {SCALES[w]: pex(w, g[SCALES[w]]) for w in SCALES}
    L = ["# OTA1 / OTA2 layout (analog/layout/ota_layout.py): schematic vs Magic RC extraction,",
         "# not silicon. Same testbenches and limits as analog/results/ota1.txt. half = bias at",
         "# the R21 low limit. '+Ci': OTA1 input load = own Cin + the Ci array's stray "
         f"({CI_STRAY_FF} fF), not loop.cp_ff"]
    for k, s in SCALES.items():
        L.append(f"# {k} area {ota_layout.area_um2(*g[s]):.0f} um2 (limit {S[k + '.area_um2_max']:.0f})")
    L.append("ota   netlist    corner   T[C]  GBW[MHz]  PM[deg]  A0[dB]  settle[ns]  half[ns]  "
             "Cin[fF]  Cout[fF]  noise[uVrms]")
    T._tb_open = tb_open
    for which, s in SCALES.items():
        for tag, net in (("schematic", sch), ("layout", lay), ("layout+Ci", lay)):
            if tag == "layout+Ci" and which != "ota1":
                continue
            ota.netlist = lambda scale=1.0, chop=False: net[scale]
            for pt in (("typical", 27), ("ss", 125)):
                cfg = T._cfg(which)
                if tag == "layout+Ci":
                    cfg["cp"] = cfg["cin_max"] + CI_STRAY_FF
                a, c = T.ac_point(cfg, *pt), T.cap_point(cfg, *pt)
                # the replica OTA of tb_open adds the same noise power again
                n = T.noise_point(cfg, *pt)["vrms"] * 1e6 / 2 ** 0.5
                t, h = (T.settle_point(cfg, *pt, half=x)["t_settle"] * 1e9 for x in (False, True))
                L.append(f"{which:5s} {tag:10s} {pt[0]:8s} {pt[1]:4d} {a['fu'] / 1e6:9.1f} {a['pm']:8.1f} "
                         f"{a['a0_db']:7.1f} {t:11.1f} {h:9.1f} {c['cin_ff']:8.1f} {c['cout_ff']:9.1f} {n:13.2f}")
    cg = {k: cmfb_layout.generate(k) for k in SCALES.values()}
    areas = [ota_layout.area_um2(*v) for v in cg.values()]
    L.append(f"# sc_cmfb layout: OTA1's {areas[0]:.0f} um2 + OTA2's {areas[1]:.0f} um2 "
             f"(limit for both {S['cmfb.area_um2_max']:.0f})")
    text = "\n".join(L) + "\n"
    with open(os.path.join(ANALOG, "results", "ota_layout.txt"), "w") as f:
        f.write(text)
    print(text)


if __name__ == "__main__":
    report()
