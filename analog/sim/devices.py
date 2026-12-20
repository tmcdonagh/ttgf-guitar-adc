# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""gm/ID, noise and MOS-cap characterization of the gf180mcuD devices (ngspice via spice.py).

    .venv/bin/python analog/sim/devices.py   -> analog/results/gmid_<dev>.csv, gmid.png, moscap.txt

Bias convention: source (and bulk) at its rail, |VDS| = 1.65 V (VDD/2 at 3.3 V), |VGS| swept
0..3.3 V in 0.05 V steps; PMOS values are magnitudes. Tables are for the reference width
REF_W_UM = 10 um; id_per_w, gm/ID, gds/ID and ft are width independent, svg_1k is NOT
(thermal part ~ 1/gm, flicker part ~ 1/(W*L)): use svg_1k_at() for a specific W, L, ID.
Noise: ngspice .noise, drain held by a 1 MH inductor (AC open, DC short), input-referred
(gate) voltage PSD at 1 kHz, in V^2/Hz. ft = gm / (2 pi cgg) with cgg the gate
capacitance from an AC gate-current run (interpolated from the 0.15 V noise grid). L below a device's Lmin is not valid (ValueError / skipped).
The `typical` tables are cached as CSV in analog/results; other corners are simulated on
first use.

Model finding (typical, W=40 L=2 ID=50 uA, 03v3): NMOS/PMOS 1 kHz noise power ratio is only
~2.1x (prior art 3.6x). The 1/f exponents differ in the model (NMOS S ~ f^-0.95, PMOS
f^-1.1), so the ratio is 0.66 at 1 Hz and 2.1 at 1 kHz; the thermal floor ratio (PMOS/NMOS
~2.3) follows gm (PMOS gm/ID is ~2x lower at equal ID). `.noise` vectors come back from spice.run unchanged (onoise_spectrum,
inoise_spectrum, in V/sqrt(Hz)), so spice.py needed no change.
"""
from __future__ import annotations

import functools
import os
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from spice import run

RESULTS = os.path.join(os.path.dirname(__file__), "..", "results")
VDD = 3.3
VDS = 1.65
REF_W_UM = 10.0
LS_UM = (0.28, 0.5, 1.0, 2.0, 4.0, 8.0)
# minimum drawn length per device (model bin lmin); below it ngspice rejects the instance
LMIN_UM = {"nfet_03v3": 0.28, "pfet_03v3": 0.28, "nfet_06v0": 0.6, "pfet_06v0": 0.5,
           "nfet_06v0_nvt": 1.8}
DEVICES = tuple(LMIN_UM)
COLS = ("vgs", "id_per_w", "gm_id", "gds_id", "ft", "svg_1k")
VGS_GRID = np.round(np.arange(0.0, 3.3001, 0.05), 3)
NOISE_VGS = np.round(np.arange(0.0, 3.3001, 0.15), 3)


def valid_ls(dev: str) -> tuple[float, ...]:
    _check(dev)
    return tuple(L for L in LS_UM if L >= LMIN_UM[dev] - 1e-9)


def _check(dev):
    if dev not in LMIN_UM:
        raise ValueError(f"unknown device {dev!r}; known: {DEVICES}")


def _is_p(dev):
    return dev.startswith("pfet")


def _inst(dev, W, L):
    """Netlist lines: Vg (gate, AC 1) and device X1 with drain node d; source at its rail."""
    return f"X1 d g s s {dev} w={W}u l={L}u\n"


def _dc_netlist(dev, W, L):
    if _is_p(dev):
        return (f"Vs s 0 {{vdd}}\nVd d 0 {{vdd-{VDS}}}\nVg g s 0\n" + _inst(dev, W, L)
                + f".dc Vg 0 -{VGS_GRID[-1]} -0.05\n"
                ".save @m.x1.m0[gm] @m.x1.m0[id] @m.x1.m0[gds] v(g)\n")
    return (f"Vs s 0 0\nVd d 0 {VDS}\nVg g s 0\n" + _inst(dev, W, L)
            + f".dc Vg 0 {VGS_GRID[-1]} 0.05\n"
            ".save @m.x1.m0[gm] @m.x1.m0[id] @m.x1.m0[gds] v(g)\n")


def _noise_netlist(dev, W, L, vgs, card):
    s = -vgs if _is_p(dev) else vgs
    vdrain = f"{{vdd-{VDS}}}" if _is_p(dev) else f"{VDS}"
    vsrc = "{vdd}" if _is_p(dev) else "0"
    return (f"Vs s 0 {vsrc}\nVdd dd 0 {vdrain}\nLd dd d 1e6\nVg g s {s} ac 1\n"
            + _inst(dev, W, L) + card + "\n")


def _noise_1k(dev, W, L, vgs, corner="typical", temp=27) -> float:
    d = run(_noise_netlist(dev, W, L, vgs, ".noise v(d) Vg lin 1 1000 1000"), corner=corner, temp=temp)
    return float(d["inoise_spectrum"][0] ** 2)


def _cgg(dev, W, L, vgs, corner="typical", temp=27, f_hz=1e6) -> float:
    """Gate capacitance [F] from the AC gate current, drain/source AC-grounded. (BSIM4's
    @m[cgg] op-point output is identically 0 in a .dc sweep for pfet_06v0 and nfet_06v0_nvt.)"""
    s = -vgs if _is_p(dev) else vgs
    vd = f"{{vdd-{VDS}}}" if _is_p(dev) else f"{VDS}"
    vs = "{vdd}" if _is_p(dev) else "0"
    net = (f"Vs s 0 {vs}\nVd d 0 {vd}\nVg g s {s} ac 1\n" + _inst(dev, W, L)
           + f".ac lin 1 {f_hz} {f_hz}\n.save i(Vg)\n")
    return float(abs(run(net, corner=corner, temp=temp)["i(vg)"][0].imag) / (2 * np.pi * f_hz))


def _simulate(dev, L, corner, temp=27) -> np.ndarray:
    d = run(_dc_netlist(dev, REF_W_UM, L), corner=corner, temp=temp)
    vgs = np.abs(d["v(g)"]) if not _is_p(dev) else VDD - d["v(g)"]
    idv = np.abs(d["i(@m.x1.m0[id])"])
    gm = np.abs(d["@m.x1.m0[gm]"])
    gds = np.abs(d["@m.x1.m0[gds]"])
    with ThreadPoolExecutor(max_workers=1) as ex:
        sv = list(ex.map(lambda v: _noise_1k(dev, REF_W_UM, L, v, corner, temp), NOISE_VGS))
        cg = list(ex.map(lambda v: _cgg(dev, REF_W_UM, L, v, corner, temp), NOISE_VGS))
    cgg = np.interp(vgs, NOISE_VGS, cg)
    svg = 10 ** np.interp(vgs, NOISE_VGS, np.log10(sv))
    t = np.zeros(len(vgs), dtype=[(c, "f8") for c in COLS])
    t["vgs"], t["id_per_w"] = vgs, idv / REF_W_UM
    t["gm_id"], t["gds_id"] = gm / idv, gds / idv
    t["ft"], t["svg_1k"] = gm / (2 * np.pi * cgg), svg
    return t


def _csv_path(dev):
    return os.path.join(RESULTS, f"gmid_{dev}.csv")


@functools.lru_cache(maxsize=None)
def _typical_cache(dev) -> dict:
    p = _csv_path(dev)
    if not os.path.exists(p):
        return {}
    a = np.genfromtxt(p, delimiter=",", names=True)
    return {float(L): a[a["L_um"] == L][list(COLS)] for L in np.unique(a["L_um"])}


@functools.lru_cache(maxsize=None)
def _sim_cache(dev, L, corner):
    return _simulate(dev, L, corner)


def gmid_table(dev: str, L_um: float, corner: str = "typical") -> np.ndarray:
    """Structured array, columns vgs [V], id_per_w [A/um], gm_id [1/V], gds_id [1/V], ft [Hz],
    svg_1k [V^2/Hz at W=10 um], ordered by rising |VGS|."""
    _check(dev)
    if not any(abs(L_um - L) < 1e-9 for L in valid_ls(dev)):
        raise ValueError(f"L={L_um} um not valid for {dev} (Lmin {LMIN_UM[dev]}, grid {LS_UM})")
    L_um = float(L_um)
    if corner == "typical":
        hit = _typical_cache(dev).get(L_um)
        if hit is not None:
            return hit.copy()
    return _sim_cache(dev, L_um, corner).copy()


def _vgs_for_id(dev, W_um, L_um, i_d, corner="typical") -> float:
    """First guess of |VGS| from the W=10 um table scaled to W (raises outside the table range)."""
    t = gmid_table(dev, L_um, corner)
    x = np.log(t["id_per_w"] * W_um)
    if not (x[0] <= np.log(i_d) <= x[-1]):
        raise ValueError(f"i_d={i_d:g} A (ID/W={i_d / W_um:.3g} A/um) outside table range "
                         f"{t['id_per_w'][0]:.3g}..{t['id_per_w'][-1]:.3g} A/um for {dev} L={L_um}")
    return float(np.interp(np.log(i_d), x, t["vgs"]))


def _op(dev, W, L, vgs, corner="typical"):
    """(id, gm) at |VGS|=vgs, |VDS|=1.65 V for the actual W, L."""
    s = -vgs if _is_p(dev) else vgs
    vd = f"{{vdd-{VDS}}}" if _is_p(dev) else f"{VDS}"
    vs = "{vdd}" if _is_p(dev) else "0"
    net = (f"Vs s 0 {vs}\nVd d 0 {vd}\nVg g s {s}\n" + _inst(dev, W, L)
           + f".dc Vg {s} {s} 0.1\n.save @m.x1.m0[gm] @m.x1.m0[id]\n")
    r = run(net, corner=corner)
    return abs(float(r["i(@m.x1.m0[id])"][0])), abs(float(r["@m.x1.m0[gm]"][0]))


ID_TOL = 0.02


def _bias(dev, W_um, L_um, i_d, corner="typical"):
    """|VGS| and gm at which the simulated ID (actual W, L) is within 2 % of i_d. Starts from the
    table-scaled VGS (width/binning effects can shift ID) and refines by log-secant iteration."""
    v = _vgs_for_id(dev, W_um, L_um, i_d, corner)
    pts = []
    for _ in range(6):
        i, gm = _op(dev, W_um, L_um, v, corner)
        if abs(i / i_d - 1) <= ID_TOL:
            return v, gm, i
        pts.append((v, np.log(i)))
        if len(pts) == 1:
            slope = 1 / (0.026 * 1.4)  # weak/moderate inversion guess, dlnI/dV
        else:
            (v0, l0), (v1, l1) = pts[-2:]
            slope = (l1 - l0) / (v1 - v0) if v1 != v0 else 1 / 0.04
        v += (np.log(i_d) - np.log(i)) / slope
    raise RuntimeError(f"{dev} W={W_um} L={L_um}: could not hit ID={i_d:g} A within {ID_TOL:.0%} (got {i:g})")


def size_for(dev: str, L_um: float, gm_id: float, i_d: float, corner: str = "typical") -> float:
    """Width in um giving the requested gm/ID [1/V] at drain current i_d [A] (|VDS| = 1.65 V)."""
    t = gmid_table(dev, L_um, corner)
    g = t["gm_id"]
    if not (g[-1] <= gm_id <= g[0]):
        raise ValueError(f"gm/ID={gm_id} outside table range {g[-1]:.2f}..{g[0]:.2f}")
    ipw = float(np.exp(np.interp(-gm_id, -g, np.log(t["id_per_w"]))))
    return i_d / ipw


def svg_1k_at(dev: str, W_um: float, L_um: float, i_d: float, corner: str = "typical") -> float:
    """Gate-referred noise PSD at 1 kHz [V^2/Hz] for W, L at drain current i_d (direct .noise run;
    the simulated ID at this W is verified to be within 2 % of i_d)."""
    v, _, _ = _bias(dev, W_um, L_um, i_d, corner)
    return _noise_1k(dev, W_um, L_um, v, corner)


GAMMA = 2 / 3
FLOOR_F_HZ = 1e7  # thermal plateau: above the 1/f tail, below the gate-RC roll-off (~1e8 Hz)


def _spectrum(dev, W_um, L_um, i_d, corner):
    v, gm, _ = _bias(dev, W_um, L_um, i_d, corner)
    d = run(_noise_netlist(dev, W_um, L_um, v, f".noise v(d) Vg dec 20 1 {FLOOR_F_HZ:g}"), corner=corner)
    return d["frequency"].real, d["inoise_spectrum"] ** 2, gm


def _corner_direct(f, s, floor):
    above = s > 2 * floor
    if not above.any():
        return 0.0
    i = int(np.nonzero(above)[0][-1])
    if i + 1 >= len(f):
        return float(f[-1])
    lf, ls = np.log10(f), np.log10(s / floor)
    return float(10 ** (lf[i] + (np.log10(2) - ls[i]) * (lf[i + 1] - lf[i]) / (ls[i + 1] - ls[i])))


def flicker_corner_check(dev, W_um, L_um, i_d, corner="typical") -> dict:
    """Flicker corner three ways: `fc_direct` (S = 2*floor crossing), `fc_fit` (power-law fit of
    S - floor over 10 Hz-10 kHz extrapolated to the floor), and the floor itself against the
    analytic 4 k T gamma / gm (gamma = 2/3, gm from the simulated op point)."""
    f, s, gm = _spectrum(dev, W_um, L_um, i_d, corner)
    floor = float(s[-1])
    fc = _corner_direct(f, s, floor)
    m = (f >= 10) & (f <= 1e4)
    alpha, lnA = np.polyfit(np.log(f[m]), np.log(s[m] - floor), 1)
    fc_fit = float(np.exp((np.log(floor) - lnA) / alpha))
    th = 4 * 1.380649e-23 * 300.15 * GAMMA / gm
    return dict(fc_direct=fc, fc_fit=fc_fit, slope=float(-alpha), floor=floor, floor_th=th,
                floor_ratio=floor / th, gm=gm, s1k=float(np.interp(1e3, f, s)))


def flicker_corner_hz(dev: str, W_um: float, L_um: float, i_d: float, corner: str = "typical") -> float:
    """Frequency where the 1/f part of the gate-referred noise equals the thermal floor
    (S(f) = 2*S_floor, floor = S at 10 MHz, the plateau before gate-RC roll-off). The
    simulated ID is verified to be within 2 % of i_d."""
    f, s, _ = _spectrum(dev, W_um, L_um, i_d, corner)
    return _corner_direct(f, s, float(s[-1]))


# ---------------------------------------------------------------- MOS cap
MOSCAP_W_UM = 10.0
MOSCAP_L_UM = 10.0


def _moscap_netlist(vg, card):
    return (f"Vg g 0 {vg} ac 1\nX1 0 g 0 0 nfet_03v3 w={MOSCAP_W_UM}u l={MOSCAP_L_UM}u\n{card}\n")


def moscap_density(vg: float, corner: str = "typical", f_hz: float = 1e5) -> float:
    """Gate cap density [fF/um^2] of an nfet_03v3 (D=S=B=0) at gate bias vg, from the AC gate
    current (C = |Im i| / 2 pi f)."""
    d = run(_moscap_netlist(vg, f".ac lin 1 {f_hz} {f_hz}\n.save i(Vg)"), corner=corner)
    c = abs(d["i(vg)"][0].imag) / (2 * np.pi * f_hz)
    return float(c / (MOSCAP_W_UM * MOSCAP_L_UM) * 1e15)  # F/um^2 -> fF/um^2


def _moscap_text() -> str:
    lines = [f"# nfet_03v3 MOS cap (D=S=B=0), W=L={MOSCAP_W_UM:g} um, typical 27 C",
             "# C from AC gate current at 100 kHz; fF/um^2 over drawn W*L (incl. overlap)",
             "# bias[V]  C_ac[fF/um^2]  cgg_op[fF/um^2]"]
    d = run(_moscap_netlist(0, ".dc Vg 0 3.3 0.1\n.save @m.x1.m0[cgg] v(g)"))
    cgg = dict(zip(np.round(d["v(g)"], 2), d["@m.x1.m0[cgg]"]))
    for vg in (0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.3):
        lines.append(f"{vg:7.2f}  {moscap_density(vg):10.3f}  "
                     f"{abs(cgg[round(vg, 2)]) / (MOSCAP_W_UM * MOSCAP_L_UM) * 1e15:10.3f}")
    hi = [moscap_density(v) for v in (1.5, 2.0, 2.5, 3.0, 3.3)]
    lines.append(f"# bias > 1 V (accumulation/inversion): {min(hi):.2f}..{max(hi):.2f} fF/um^2")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- regeneration
def generate(corner="typical"):
    os.makedirs(RESULTS, exist_ok=True)
    for dev in DEVICES:
        rows = []
        for L in valid_ls(dev):
            t = _simulate(dev, L, corner)
            rows.append(np.column_stack([np.full(len(t), L)] + [t[c] for c in COLS]))
            print(dev, L, "done", flush=True)
        np.savetxt(_csv_path(dev), np.vstack(rows), delimiter=",", comments="",
                   header="L_um," + ",".join(COLS), fmt="%.6e")
    _typical_cache.cache_clear()
    plot()
    open(os.path.join(RESULTS, "moscap.txt"), "w").write(_moscap_text())


def plot():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axs = plt.subplots(2, 3, figsize=(15, 8))
    for ax, dev in zip(axs.flat, DEVICES):
        for L in valid_ls(dev):
            t = gmid_table(dev, L)
            ax.loglog(t["id_per_w"], t["gm_id"], label=f"L={L:g}")
        ax.set(title=dev, xlabel="ID/W [A/um]", ylabel="gm/ID [1/V]")
        ax.grid(True, which="both", alpha=0.3)
        ax.legend(fontsize=7)
    ax = axs.flat[-1]
    for dev in DEVICES:
        t = gmid_table(dev, 1.0 if 1.0 in valid_ls(dev) else valid_ls(dev)[0])
        ax.semilogx(t["gm_id"], t["ft"], label=dev)
    ax.set(title="ft vs gm/ID (smallest L >= 1 um)", xlabel="gm/ID [1/V]", ylabel="ft [Hz]", yscale="log")
    ax.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(os.path.join(RESULTS, "gmid.png"), dpi=110)


if __name__ == "__main__":
    generate()
