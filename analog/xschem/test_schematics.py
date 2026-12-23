# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""Plan 2 Task 14: the xschem schematics are the same circuits as the blocks' netlist().

The schematics are read from the repository, not regenerated, so a change of a block's netlist()
(or a hand edit of a schematic) fails here until make_schematics.py is run again."""
import glob
import os
import re
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ANALOG = os.path.dirname(HERE)
REPO = os.path.dirname(ANALOG)
sys.path[:0] = [HERE, os.path.join(ANALOG, "layout"), os.path.join(ANALOG, "blocks")]
import make_schematics as MS  # noqa: E402
import stdcells  # noqa: E402

CELLS = list(MS.subckts())
# what the PDK symbols write and our netlists leave at the model's default
DEFAULTS = {"nf": 1.0, "m": 1.0, **dict.fromkeys("ad as pd ps nrd nrs sa sb sd".split(), 0.0)}
SUFFIX = {"f": 1e-15, "p": 1e-12, "n": 1e-9, "u": 1e-6, "m": 1e-3, "k": 1e3, "": 1.0}


def iic(cmd, cwd):
    return subprocess.run([os.path.join(REPO, "scripts", "tooling", "iic.sh"), "bash", "-c", cmd],
                          cwd=cwd, stdin=subprocess.DEVNULL, capture_output=True, text=True)


@pytest.fixture(scope="module")
def drawn(tmp_path_factory):
    """{cell: SPICE text xschem writes for its schematic}"""
    out = tmp_path_factory.mktemp("xschem")
    r = iic("".join(f"xschem -n -s -q -x -r -o {out} {c}.sch\n" for c in CELLS) + "true", HERE)
    # xschem's own checks: ports and symbol pins agree. "undriven" is noise here (passive device pins)
    errors = [e for e in re.findall(r"Error: .*", r.stdout + r.stderr) if "undriven node" not in e]
    assert r.returncode == 0 and not errors, errors
    return {c: (out / f"{c}.spice").read_text() for c in CELLS}


def value(text):
    m = re.fullmatch(r"([-+0-9.e]+)([fpnumk]?)", text.lower())
    return float(m[1]) * SUFFIX[m[2]] if m else text.lower()


def devices(spice, cell):
    """({device: (nodes and model, {parameter: value})}, ports) of one subcircuit"""
    text = re.sub(r"\n\+", " ", spice)
    body = re.search(rf"^\.subckt {cell} ([^\n]*)\n(.*?)^\.ends", text, re.M | re.S | re.I)
    assert body, f"no .subckt {cell} in\n{text[:1500]}"
    out = {}
    for line in body[2].splitlines():
        if not line.strip() or line.startswith("*"):
            continue
        name, *rest = line.split()
        pos = [t.lower() for t in rest if "=" not in t]
        par = {**DEFAULTS, **{k.lower(): value(v) for k, v in (t.split("=") for t in rest if "=" in t)}}
        if name[0] in "CR":
            pos[2] = value(pos[2])
        assert name.lower() not in out, f"{cell}: two devices named {name}"
        out[name.lower()] = pos, par
    return out, body[1].lower().split()


@pytest.mark.parametrize("cell", CELLS)
def test_same_devices(cell, drawn):
    """Same device names, nodes, models, sizes and port order (stricter than netgen)."""
    got, gp = devices(drawn[cell], cell)
    want, wp = devices(MS.subckts()[cell], cell)
    assert gp == wp
    assert set(got) == set(want)
    for name in want:
        assert got[name][0] == pytest.approx(want[name][0]), name
        assert got[name][1].keys() - want[name][1].keys() <= set(DEFAULTS), name
        assert got[name][1] == pytest.approx(want[name][1]), name


@pytest.mark.parametrize("cell", CELLS)
def test_netlist_equivalence(cell, drawn, tmp_path):
    ref = stdcells.reference("\n".join(MS.subckts().values()))
    cells = ref[:ref.index(".subckt " + CELLS[0])]
    (tmp_path / "a.spice").write_text(cells + drawn[cell])
    (tmp_path / "b.spice").write_text(ref)
    (tmp_path / "lvs.tcl").write_text(
        "set a [readnet spice a.spice]\nset b [readnet spice b.spice]\n"
        f'lvs "$a {cell}" "$b {cell}" $env(PDKPATH)/libs.tech/netgen/gf180mcuD_setup.tcl lvs.rpt\n')
    r = iic("netgen -batch source lvs.tcl", tmp_path)
    rpt = (tmp_path / "lvs.rpt").read_text()
    assert "Final result: Circuits match uniquely" in rpt, r.stdout[-2000:] + rpt[-3000:]
    assert not re.search(r"do not match|failed pin matching|Mismatch|[Pp]roperty errors", rpt), rpt[-3000:]


def test_every_schematic_has_a_picture():
    png = {os.path.basename(p)[:-4] for p in glob.glob(os.path.join(HERE, "png", "*.png"))}
    assert png == set(CELLS)
