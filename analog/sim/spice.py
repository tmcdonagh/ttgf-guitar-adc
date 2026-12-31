# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""ngspice batch harness for gf180mcuD (runs ngspice-47 in IIC-OSIC-TOOLS via iic.sh).

    from spice import run, sweep, CORNERS
    d = run(netlist, corner="ss", temp=85, vdd=3.0)   # d["v(out)"] -> np.ndarray

`netlist` is the circuit body only: elements, subckt calls, analysis cards
(.op/.dc/.ac/.tran) and `.save` lines. `run` adds the title, the PDK model
libraries for the corner, `.temp`, `.param vdd=...` (use `{vdd}` in the body)
and `.end`. Vectors come back from ngspice's binary rawfile, keyed by their
lowercase ngspice names ("time", "frequency", "v(out)", "i(vdd)", ...); AC
results are complex arrays. Only vectors named in `.save` are returned if any
.save is present.

PDK notes (gf180mcuD, ngspice-47): the models are native BSIM4, so no OSDI and
no .spiceinit are needed (ngspice is started with -n anyway). Devices are the
subckts `nfet_03v3` / `pfet_03v3` (params w, l, nf, m; instantiate with `X`).
`design.ngspice` (global params) must be loaded before `sm141064.ngspice <corner>`.

Resistors (ppolyf_u_1k etc.) are NOT in the MOS corner sections: the PDK has separate
`res_typical` / `res_ff` (sheet R -20 %) / `res_ss` (+20 %) sections. `run` loads the one
RES_CORNER maps the MOS corner to (typical/ff/ss -> res_typical/res_ff/res_ss; the skewed
fs/sf MOS corners -> res_typical, since an N/P skew says nothing about the poly sheet);
`res_corner=` overrides it, e.g. to cross every MOS corner with every resistor corner.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
import uuid
from concurrent.futures import ThreadPoolExecutor
from typing import Callable

import numpy as np

CORNERS = ("typical", "ff", "ss", "fs", "sf")
RES_CORNERS = ("res_typical", "res_ff", "res_ss")
RES_CORNER = {"typical": "res_typical", "ff": "res_ff", "ss": "res_ss",
              "fs": "res_typical", "sf": "res_typical"}

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
IIC = os.path.join(REPO, "scripts", "tooling", "iic.sh")
PDK_VERSION = "54435919abffb937387ec956209f9cf5fd2dfbee"
MODEL_DIR = os.path.join(
    os.path.expanduser("~"), ".ciel", "ciel", "gf180mcu", "versions", PDK_VERSION,
    "gf180mcuD", "libs.tech", "ngspice")


CONTAINER_PREFIX = "ttgf-spice-"


# The image's spinit asks for 8 OpenMP threads, which mostly spin: on the loop deck 8 threads
# took 33 s, 2 took 35 s and 1 took 43 s. With a second job running, 2 are faster than 8.
NUM_THREADS = int(os.environ.get("SIM_THREADS", 2))


class SpiceError(RuntimeError):
    pass


def _deck(netlist: str, corner: str, temp: float, vdd: float,
          res_corner: str | None = None) -> str:
    rc = res_corner or RES_CORNER[corner]
    if rc not in RES_CORNERS:
        raise ValueError(f"res_corner {rc!r} not in {RES_CORNERS}")
    return (
        "* spice.py generated deck\n"
        f".control\nset num_threads={NUM_THREADS}\n.endc\n"
        f".param vdd={vdd}\n"
        f".temp {temp}\n"
        f".include '{MODEL_DIR}/design.ngspice'\n"
        f".lib '{MODEL_DIR}/sm141064.ngspice' {corner}\n"
        f".lib '{MODEL_DIR}/sm141064.ngspice' {rc}\n"
        # the antenna cell's diodes and the ESD protection; the other blocks have none
        + (f".lib '{MODEL_DIR}/sm141064.ngspice' {rc.replace('res_', 'diode_')}\n"
           if "stdcells_pex" in netlist or "diode_" in netlist else "") +
        f"{netlist}\n"
        ".end\n"
    )


def read_raw(path: str) -> dict[str, np.ndarray]:
    """Parse the first plot of an ngspice binary rawfile."""
    with open(path, "rb") as f:
        blob = f.read()
    marker = b"Binary:\n"
    i = blob.index(marker)
    head = blob[:i].decode().splitlines()
    cplx = any(l.startswith("Flags:") and "complex" in l for l in head)
    npts = int(next(l for l in head if l.startswith("No. Points:")).split()[-1])
    nvar = int(next(l for l in head if l.startswith("No. Variables:")).split()[-1])
    k = head.index("Variables:") + 1
    names = [head[k + j].split("\t")[2].lower() for j in range(nvar)]
    per = 2 if cplx else 1
    a = np.frombuffer(blob, dtype="<f8", count=npts * nvar * per, offset=i + len(marker))
    a = a.reshape(npts, nvar, per)
    cols = a[..., 0] + 1j * a[..., 1] if cplx else a[..., 0]
    return {n: np.ascontiguousarray(cols[:, j]) for j, n in enumerate(names)}


def run(netlist: str, corner: str = "typical", temp: float = 27, vdd: float = 3.3,
        timeout: float = 600, res_corner: str | None = None) -> dict[str, np.ndarray]:
    if corner not in CORNERS:
        raise ValueError(f"corner {corner!r} not in {CORNERS}")
    d = tempfile.mkdtemp(prefix="spice_", dir="/tmp")  # /tmp is mounted 1:1 in the container
    try:
        cir, raw = os.path.join(d, "deck.cir"), os.path.join(d, "out.raw")
        with open(cir, "w") as f:
            f.write(_deck(netlist, corner, temp, vdd, res_corner))
        name = f"{CONTAINER_PREFIX}{os.getpid()}-{uuid.uuid4().hex[:8]}"
        try:
            p = subprocess.run([IIC, "ngspice", "-n", "-b", "-r", raw, "-o", os.path.join(d, "log"), cir],
                               capture_output=True, text=True, timeout=timeout,
                               env={**os.environ, "IIC_NAME": name})
        except BaseException:
            # killing the docker client does not stop the container
            subprocess.run(["docker", "kill", name], capture_output=True)
            raise
        log = ""
        if os.path.exists(os.path.join(d, "log")):
            log = open(os.path.join(d, "log")).read()
        if p.returncode != 0 or not os.path.exists(raw) or os.path.getsize(raw) == 0:
            raise SpiceError(f"ngspice failed (rc={p.returncode})\n{p.stderr[-2000:]}\n{log[-3000:]}")
        return read_raw(raw)
    finally:
        shutil.rmtree(d, ignore_errors=True)


def run_ctl(netlist: str, vectors, corner: str = "typical", temp: float = 27,
            vdd: float = 3.3, timeout: float = 600,
            res_corner: str | None = None) -> dict[str, np.ndarray]:
    """Like run(), but through an ngspice .control block: `run`, then `write` only `vectors`
    (e.g. ["v(bit)", "v(x.o1p)"]) to a binary rawfile. Use it for long transients with
    `.options interp`: interp only thins the IN-MEMORY vectors (the -r rawfile that run()
    streams gets a row per internal time step whatever interp says). The netlist still
    carries its own .tran and .save lines (.save limits what ngspice keeps in memory)."""
    if corner not in CORNERS:
        raise ValueError(f"corner {corner!r} not in {CORNERS}")
    d = tempfile.mkdtemp(prefix="spice_", dir="/tmp")
    try:
        cir, raw = os.path.join(d, "deck.cir"), os.path.join(d, "out.raw")
        ctl = ("\n.control\nset filetype=binary\nrun\n"
               f"write {raw} {' '.join(vectors)}\nquit\n.endc\n")
        with open(cir, "w") as f:
            f.write(_deck(netlist + ctl, corner, temp, vdd, res_corner))
        name = f"{CONTAINER_PREFIX}{os.getpid()}-{uuid.uuid4().hex[:8]}"
        try:
            p = subprocess.run([IIC, "ngspice", "-n", "-b", "-o", os.path.join(d, "log"), cir],
                               capture_output=True, text=True, timeout=timeout,
                               env={**os.environ, "IIC_NAME": name})
        except BaseException:
            subprocess.run(["docker", "kill", name], capture_output=True)
            raise
        log = ""
        if os.path.exists(os.path.join(d, "log")):
            log = open(os.path.join(d, "log")).read()
        if p.returncode != 0 or not os.path.exists(raw) or os.path.getsize(raw) == 0:
            raise SpiceError(f"ngspice failed (rc={p.returncode})\n{p.stderr[-2000:]}\n{log[-3000:]}")
        return read_raw(raw)
    finally:
        shutil.rmtree(d, ignore_errors=True)


def sweep(netlist_fn: Callable[..., str], corners=CORNERS, temps=(27,), vdds=(3.3),
          jobs: int = 2) -> list[tuple[str, float, float, dict]]:
    """Run netlist_fn(corner, temp, vdd) over the grid; returns (corner, temp, vdd, data).
    jobs defaults to 2 (repo rule: never more than two heavy jobs)."""
    if isinstance(vdds, (int, float)):
        vdds = (vdds,)
    grid = [(c, t, v) for c in corners for t in temps for v in vdds]

    def one(pt):
        c, t, v = pt
        return (c, t, v, run(netlist_fn(c, t, v), corner=c, temp=t, vdd=v))

    with ThreadPoolExecutor(max_workers=jobs) as ex:
        return list(ex.map(one, grid))
