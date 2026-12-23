# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""Plan 2 Task 10: MOM unit capacitor and common-centroid array, plus the block DRC / LVS /
PEX scripts every later layout task uses. Values are Magic extraction, NOT silicon."""
import os
import re
import subprocess
import sys

import gdstk
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ANALOG = os.path.dirname(HERE)
REPO = os.path.dirname(ANALOG)
sys.path[:0] = [HERE, ANALOG]
import momcap  # noqa: E402
import specs  # noqa: E402

S = specs.load()
OUT = os.path.join(REPO, "build", "layout")


def script(name, *args):
    return subprocess.run([os.path.join(REPO, "scripts", name), *map(str, args)],
                          capture_output=True, text=True, timeout=900)


@pytest.fixture(scope="module")
def unit():
    return momcap.generate(momcap.UNIT_FF, 1, 1, [["c"]], dummies=False, name="momcap_one")


@pytest.fixture(scope="module")
def int1():
    """One side of int1: Cs 500, Ci 2000, Cdac 375 fF = 4 + 16 + 3 units of 125 fF."""
    return momcap.generate(momcap.UNIT_FF, 5, 5, momcap.INT1, name="momcap_int1")


@pytest.fixture(scope="module")
def unit_caps(unit):
    return momcap.extract(*unit)


@pytest.fixture(scope="module")
def int1_caps(int1):
    return momcap.extract(*int1)


def test_int1_unit_counts_match_the_loop_ratios():
    n = {k: sum(r.count(k) for r in momcap.INT1) for k in ("cs", "ci", "cdac")}
    assert {k: v * momcap.UNIT_FF for k, v in n.items()} == {
        k: S[f"loop.{k}_ff"] for k in n}


def test_int1_is_common_centroid():
    for k in ("cs", "ci", "cdac"):
        at = [(r, c) for r, row in enumerate(momcap.INT1) for c, v in enumerate(row) if v == k]
        assert sum(r for r, _ in at) / len(at) == 2 and sum(c for _, c in at) / len(at) == 2, k


def test_generate_rejects_an_assignment_of_the_wrong_shape():
    with pytest.raises(ValueError, match="assignment"):
        momcap.generate(momcap.UNIT_FF, 2, 2, [["a", "b"]], name="momcap_bad")


def test_layout_stays_off_metal5(int1):
    lib = gdstk.read_gds(int1[0])
    assert not {(81, 0), (41, 0)} & {tuple(x) for x in lib.layers_and_datatypes()}


@pytest.mark.parametrize("which", ["unit", "int1"])
def test_drc_clean(which, request):
    r = script("drc_block.sh", *request.getfixturevalue(which))
    assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-1000:]


def test_drc_script_fails_on_a_spacing_error(tmp_path):
    lib = gdstk.Library()
    c = lib.new_cell("bad")
    c.add(gdstk.rectangle((0, 0), (2, 1), layer=36), gdstk.rectangle((0, 1.1), (2, 2), layer=36))
    lib.write_gds(tmp_path / "bad.gds")
    r = script("drc_block.sh", tmp_path / "bad.gds", "bad")
    assert r.returncode == 1 and re.search(r"magic DRC: [1-9]", r.stdout), r.stdout + r.stderr
    assert re.search(r"klayout DRC: [1-9]", r.stdout), r.stdout + r.stderr


def test_unit_value(unit_caps):
    c = unit_caps[frozenset(("c_a", "c_b"))]
    assert c == pytest.approx(momcap.UNIT_FF, rel=0.02)
    assert c == pytest.approx(momcap.UNIT, rel=0.002)  # the recorded number is this number
    w, h = momcap.unit_size(momcap.UNIT_FF)
    assert 0.5 * 0.8 <= c / (w * h) <= 1.0 * 1.2


def test_array_ratio(int1_caps):
    c = {k: int1_caps[frozenset((f"{k}_a", f"{k}_b"))] for k in ("cs", "ci", "cdac")}
    for k in ("cs", "cdac"):
        nom = S["loop.ci_ff"] / S[f"loop.{k}_ff"]
        assert c["ci"] / c[k] == pytest.approx(nom, rel=0.02), (k, c)


def test_all_loop_caps_fit_the_area_allocation():
    """Both sides, int1 + int2, as separate arrays; loop.area_um2_max is the allocation."""
    assert [r.count("cs2") * momcap.UNIT_FF for r in momcap.INT2] == [S["loop.cs2_ff"]]
    assert [r.count("ci2") * momcap.UNIT_FF for r in momcap.INT2] == [S["loop.ci2_ff"]]
    assert momcap.CDAC2_FF == S["loop.cdac2_ff"]
    assert 0 < momcap.loop_area_um2() <= S["loop.area_um2_max"]


def test_array_lvs(int1, tmp_path):
    ref = tmp_path / "ref.spice"
    ref.write_text(momcap.netlist(momcap.INT1, "momcap_int1"))
    r = script("lvs_block.sh", *int1, ref)
    assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-1000:]


def test_lvs_script_fails_on_a_miswired_unit(int1, tmp_path):
    bad = [list(r) for r in momcap.INT1]
    bad[1][1] = "ci"  # layout has cs here
    ref = tmp_path / "bad.spice"
    ref.write_text(momcap.netlist(bad, "momcap_int1"))
    r = script("lvs_block.sh", *int1, ref)
    assert r.returncode == 1 and "LVS FAIL" in r.stdout, r.stdout + r.stderr


def test_lvs_script_fails_on_an_open_between_two_equal_labels(tmp_path):
    """Magic joins unconnected metal that carries the same label; that must not pass."""
    lib = gdstk.Library()
    c = lib.new_cell("split")
    for x in (0, 5):
        c.add(gdstk.rectangle((x, 0), (x + 2, 1), layer=36),
              gdstk.Label("n", (x + 1, 0.5), layer=36, texttype=10))
    lib.write_gds(tmp_path / "split.gds")
    (tmp_path / "ref.spice").write_text(".subckt split n\n.ends\n")
    r = script("lvs_block.sh", tmp_path / "split.gds", "split", tmp_path / "ref.spice")
    assert r.returncode == 1 and "unconnected node" in r.stdout, r.stdout + r.stderr


def test_pex_gives_devices_resistors_and_capacitors():
    """On a PDK inverter: a MOM cap alone has no device to drive a wire resistance."""
    pdk = re.search(r'PDK_VERSION="(\w+)"', open(
        os.path.join(REPO, "scripts", "tooling", "iic.sh")).read())[1]
    lib = "gf180mcu_fd_sc_mcu7t5v0"
    gds = os.path.expanduser(f"~/.ciel/ciel/gf180mcu/versions/{pdk}/gf180mcuD/libs.ref/{lib}/gds/{lib}.gds")
    r = script("pex_block.sh", gds, f"{lib}__inv_4")
    assert r.returncode == 0, r.stdout + r.stderr
    with open(r.stdout.strip()) as f:
        text = f.read()
    assert [len(re.findall(rf"^{k}\d+ ", text, re.M)) > 0 for k in "XRC"] == [True] * 3, text


def test_results_file_matches_the_extraction(unit_caps, int1_caps):
    with open(os.path.join(ANALOG, "results", "momcap.txt")) as f:
        assert f.read() == momcap.report(unit_caps, int1_caps)
