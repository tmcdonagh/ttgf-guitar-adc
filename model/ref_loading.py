# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
#
# Approach adapted from robertliu4/501-delta-sigma-adc model/ref_loading.py
# (https://github.com/robertliu4/501-delta-sigma-adc, Copyright its authors,
# Apache-2.0; see NOTICE): a charge-level modulator with a 3-node resistor
# ladder + decap reference solved exactly every half period. Rewritten for
# this loop: fs 6.144 MHz, a1 = b1 = 1/4, int2 1/4 and 1/8, a single-ended
# input sampled against VCM, top-plate shorting of the input caps in the
# separate-DAC scheme, and an optional VCM pad node (external decoupling).
"""Reference loading by the 1-bit feedback DAC: shared Cs/Cdac vs separate.

    .venv/bin/python -m model.ref_loading     # prints the table used in
                                              # docs/analog-arch.md (b)

What is modelled. A fully differential 2nd-order 1-bit SC loop with ideal
op-amps and switches. Every capacitor's top-plate voltage is tracked; each
half period the caps that connect to a reference node share charge with its
decap at the switching instant, then the ladder (VDD -> VREFP -> VCM ->
VREFN -> GND, plus an optional pad resistor + external cap on VCM) recovers
for the rest of the phase, solved exactly with a matrix exponential. The
integrators receive the charge each cap actually delivers, so any reference
error that depends on the bit history shows up as distortion in the
bitstream.

Phases (docs/analog-arch.md, timing): phi1 samples (Cs1p <- the input,
Cs1n <- VCM, Cs2 <- x1, Cdacs reset to VCM), phi2 integrates with the bit v
decided from x2 before phi2 (full-delay loop, same order as
model/adc_behav.py).

Schemes for the first integrator (int2 always has its own Cdac2, because
its input and feedback gains differ: 1/4 and 1/8):
  shared    Cs1 is also the DAC cap: in phi2 the Cs1p top plate goes to
            VREFP (v = +1) or VREFN, Cs1n to the other. Full scale = spread.
  separate  Cs1 samples the input in phi1 and in phi2 the two Cs1 top plates
            are shorted together (no reference node, no common-mode charge).
            Cdac1 is reset to VCM in phi1 and switched to VREFP/VREFN in
            phi2, so each reference node takes the same charge every cycle.
            Cdac1 * spread = Cs1 * FS.
"""
from dataclasses import dataclass, replace
import math

import numpy as np
from scipy.linalg import expm

from model.adc_behav import FS_MOD, K_B, OSR

N_BITS = 2 ** 16


@dataclass(frozen=True)
class Cfg:
    scheme: str = "shared"      # "shared" or "separate"
    vdd: float = 3.3
    fs: float = FS_MOD
    fs_v: float = 1.8           # differential full scale (V peak)
    sep_spread: float = 2.4     # VREFP - VREFN in the separate scheme (V)
    i_lad: float = 100e-6       # ladder current (A)
    c_dec: float = 10e-12       # on-chip decap on each of VREFP, VCM, VREFN
    cs1: float = 500e-15        # per side (study point)
    r_pad: float = 0.0          # VCM pad series R (ohm); 0 = no pad node
    c_ext: float = 0.0          # external VCM decoupling on ua[2] (F)

    @property
    def spread(self):
        return self.fs_v if self.scheme == "shared" else self.sep_spread

    @property
    def ci1(self):
        return 4 * self.cs1                       # a1 = b1 = 1/4

    @property
    def cdac1(self):
        return self.cs1 * self.fs_v / self.spread

    @property
    def cs2(self):
        return self.cs1 / 4

    @property
    def ci2(self):
        return 4 * self.cs2                       # int2 input gain 1/4

    @property
    def cdac2(self):
        return self.ci2 * self.fs_v / (8 * self.spread)   # feedback 1/8

    @property
    def has_pad(self):
        return self.r_pad > 0 and self.c_ext > 0


def ladder(c):
    """Conductance matrix G, source b and nominal taps for nodes
    [VREFP, VCM, VREFN(, VCM_pad)]."""
    vcm = c.vdd / 2
    taps = np.array([vcm + c.spread / 2, vcm, vcm - c.spread / 2])
    seg = np.array([c.vdd - taps[0], taps[0] - taps[1], taps[1] - taps[2],
                    taps[2]])
    g = c.i_lad / seg
    G = np.array([[g[0] + g[1], -g[1], 0.0],
                  [-g[1], g[1] + g[2], -g[2]],
                  [0.0, -g[2], g[2] + g[3]]])
    b = np.array([g[0] * c.vdd, 0.0, 0.0])
    if c.has_pad:
        gp = 1.0 / c.r_pad
        G = np.pad(G, ((0, 1), (0, 1)))
        G[1, 1] += gp
        G[1, 3] = G[3, 1] = -gp
        G[3, 3] = gp
        b = np.append(b, 0.0)
        taps = np.append(taps, vcm)
    return G, b, taps


def _node_caps(c, phase):
    """Capacitance on each node during `phase` (decap + attached caps)."""
    cd = np.array([c.c_dec, c.c_dec, c.c_dec])
    if c.scheme == "shared":
        if phase == 2:     # one Cs1 + one Cdac2 on each reference
            cd += [c.cs1 + c.cdac2, 0.0, c.cs1 + c.cdac2]
        else:              # Cs1n samples VCM, both Cdac2 reset to VCM
            cd += [0.0, c.cs1 + 2 * c.cdac2, 0.0]
    else:
        if phase == 2:     # one Cdac1 + one Cdac2 on each reference
            cd += [c.cdac1 + c.cdac2, 0.0, c.cdac1 + c.cdac2]
        else:              # Cs1n samples VCM, all four Cdacs reset to VCM
            cd += [0.0, c.cs1 + 2 * (c.cdac1 + c.cdac2), 0.0]
    if c.has_pad:
        cd = np.append(cd, c.c_ext)
    return cd


def _propagator(G, b, cnode, dt):
    """Exact affine map V(t+dt) = A V(t) + d for C dV/dt = -G V + b."""
    A = expm(-np.diag(1.0 / cnode) @ G * dt)
    vss = np.linalg.solve(G, b)
    return A, (np.eye(len(b)) - A) @ vss


def tau_max(c):
    """Slowest time constant (s) of the reference network in phi2."""
    G, _, _ = ladder(c)
    ev = np.linalg.eigvals(np.diag(1.0 / _node_caps(c, 2)) @ G)
    return float(1.0 / np.min(ev.real))


def simulate(c, amp, fbin, n=N_BITS):
    """Bitstream (+-1) for a sine of `amp` V (differential) at bin `fbin`."""
    G, b, taps = ladder(c)
    th = 0.5 / c.fs
    c1, c2 = _node_caps(c, 1), _node_caps(c, 2)
    A1, d1 = _propagator(G, b, c1, th)
    A2, d2 = _propagator(G, b, c2, th)
    P, M, Nn = 0, 1, 2
    vcm0 = c.vdd / 2
    shared = c.scheme == "shared"
    cs1, cd1, cs2, cd2 = c.cs1, c.cdac1, c.cs2, c.cdac2
    ci1, ci2 = c.ci1, c.ci2
    V = np.linalg.solve(G, b)
    # top plates entering phi2 (the values phi1 left them at)
    t_cs1n = vcm0          # Cs1n (shared: at the reference it was dumped on)
    vm1 = vcm0             # VCM at the end of phi1 (Cdac reset value)
    u = amp * np.sin(2 * np.pi * fbin * np.arange(n) / n)
    x1 = x2 = 0.0
    bits = np.empty(n)
    # settle the reference network's periodic loading first (idle input)
    # (capped: an external VCM cap is a ms-scale node that starts at its DC)
    warm = min(int(40 * max(tau_max(c), th) * c.fs) + 64, 5000)
    for k in range(-warm, n):
        uk = u[k] if k >= 0 else 0.0
        up = vcm0 + uk
        v = 1.0 if x2 >= 0 else -1.0
        if k >= 0:
            bits[k] = v
        # ---- phi2: switch, share charge, recover
        Q = c2 * V
        if shared:
            tp, tn = (up, vm1) if v > 0 else (vm1, up)   # caps going to P / N
            Q[P] += cs1 * tp + cd2 * vm1
            Q[Nn] += cs1 * tn + cd2 * vm1
            Q[P] -= (cs1 + cd2) * V[P]       # the attached caps were not
            Q[Nn] -= (cs1 + cd2) * V[Nn]     # at the node before switching
        else:
            Q[P] += (cd1 + cd2) * (vm1 - V[P])
            Q[Nn] += (cd1 + cd2) * (vm1 - V[Nn])
        V = A2 @ (Q / c2) + d2
        vp_, vn_ = V[P], V[Nn]
        selp, seln = (vp_, vn_) if v > 0 else (vn_, vp_)
        if shared:
            dq1 = cs1 * ((up - selp) - (vm1 - seln))
        else:
            dq1 = cs1 * (up - vm1) - cd1 * (selp - seln)
        dq2 = cs2 * x1 - cd2 * (selp - seln)
        x1, x2 = x1 + dq1 / ci1, x2 + dq2 / ci2
        # ---- phi1: Cs1n -> VCM, Cdacs reset to VCM (they hold sel voltages)
        Q = c1 * V
        if shared:
            t_cs1n = seln
            Q[M] += cs1 * (t_cs1n - V[M]) + cd2 * (selp + seln - 2 * V[M])
        else:
            t_mid = 0.5 * (up + vm1)          # shorted Cs1 top plates
            Q[M] += (cs1 * (t_mid - V[M])
                     + (cd1 + cd2) * (selp + seln - 2 * V[M]))
        V = A1 @ (Q / c1) + d1
        vm1 = V[M]
    return bits


def analyse(bits, fbin, osr=OSR):
    """(SNDR dB, HD3 dBc, HD2 dBc) of a +-1 bitstream, band fs/(2 osr)."""
    n = len(bits)
    w = np.hanning(n)
    spec = np.abs(np.fft.rfft(bits * w)) ** 2
    bw = n // (2 * osr)
    band = lambda k: spec[k - 2:k + 3].sum()
    sig = band(fbin)
    h2, h3 = band(2 * fbin), band(3 * fbin)
    noise = spec[3:bw].sum() - sig
    return (10 * np.log10(sig / noise), 10 * np.log10(h3 / sig),
            10 * np.log10(h2 / sig))


def tone_bin(n=N_BITS, osr=OSR):
    """Odd bin about bw/9 so that the 3rd harmonic is well inside the band."""
    return int(n // (2 * osr) / 9) | 1


def run(c, amp_dbfs=-6.0, n=N_BITS):
    fbin = tone_bin(n)
    bits = simulate(c, c.fs_v * 10 ** (amp_dbfs / 20), fbin, n)
    sndr, hd3, hd2 = analyse(bits, fbin)
    return dict(sndr=sndr, hd3=hd3, hd2=hd2, tau=tau_max(c),
                f0=fbin * c.fs / n)


def ktc_factor(c):
    """In-band kT/C noise power relative to the shared scheme, same Cs1."""
    return 1.0 + (c.cdac1 / c.cs1 if c.scheme == "separate" else 0.0)


def droop(c):
    """Average-load DC shift (V) of [VREFP, VCM, VREFN] in the separate
    scheme: each reference supplies (Cdac1 + Cdac2)(VREF - VCM) per cycle."""
    G, b, taps = ladder(c)
    i = np.zeros(len(b))
    q = (c.cdac1 + c.cdac2) * c.spread / 2 * c.fs
    i[0], i[2] = -q, q
    return np.linalg.solve(G, i)[:3]


def opamp_cm_shift(c, u_dc, c_par=0.2e-12, cycles=200):
    """Steady-state shift (V) of OTA1's INPUT common mode for a DC input
    u_dc applied single-ended (Cs1p samples VCM + u, Cs1n samples VCM).

    The output CM is pinned by the CMFB, so CM charge lands on the summing
    nodes; every phi1 the Cs/Cdac bottom plates are reset to VCM, which
    leaks it (a CM switched-cap resistor). Per cycle, with t = top-plate CM
    relative to VCM and s = summing-node CM relative to VCM:
        (Ci + Cp) s' + sum C (s' - t2) = (Ci + Cp) s - sum C t1
    Shared: t1 = u/2 (one side at u), t2 = 0 (refs centred on VCM) ->
    s -> -u/2. Separate: shorted Cs1 tops float, t2 = t1 + s' (no CM
    charge); Cdac t1 = 0, t2 = 0 -> s -> 0 (the Cdac reset is the leak)."""
    ci = c.ci1 + c_par
    s = 0.1                 # start off-centre (e.g. after reset) to show it
    for _ in range(cycles):
        if c.scheme == "shared":
            s = (ci * s - c.cs1 * (u_dc / 2)) / (ci + c.cs1)
        else:
            # Cs1: t2 = t1 + s' contributes Cs (s' - t1 - s') = -Cs t1 on the
            # right and cancels its -Cs t1: no net CM charge from Cs1.
            s = (ci * s) / (ci + c.cdac1)
    return s


def main():
    base = Cfg()
    print("Reference loading (model/ref_loading.py): FD loop, fs "
          f"{base.fs / 1e6:.3f} MHz, Cs1 {base.cs1 * 1e15:.0f} fF/side, FS "
          f"{base.fs_v} V diff, -6 dBFS tone at "
          f"{tone_bin() * base.fs / N_BITS / 1e3:.2f} kHz, {N_BITS} bits")
    ideal = run(replace(base, i_lad=1e3))
    print(f"ideal references: SNDR {ideal['sndr']:.1f} dB, HD3 "
          f"{ideal['hd3']:.1f} dBc\n")
    print(f"{'scheme':9s} {'I_lad':>8s} {'decap':>6s} {'tau':>8s} "
          f"{'SNDR':>6s} {'HD3':>7s} {'HD2':>7s}")
    for scheme in ("shared", "separate"):
        for i_lad in (30e-6, 100e-6, 1e-3, 3e-3, 30e-3):
            for c_dec in (10e-12, 100e-12):
                c = replace(base, scheme=scheme, i_lad=i_lad, c_dec=c_dec)
                r = run(c)
                print(f"{scheme:9s} {i_lad * 1e6:6.0f}uA {c_dec * 1e12:4.0f}pF "
                      f"{r['tau'] * 1e9:6.1f}ns {r['sndr']:6.1f} "
                      f"{r['hd3']:7.1f} {r['hd2']:7.1f}")
    c = replace(base, scheme="separate", r_pad=500.0, c_ext=1e-6)
    r = run(c)
    print(f"separate + VCM pad (500 ohm, 1 uF): HD3 {r['hd3']:.1f} dBc, "
          f"SNDR {r['sndr']:.1f} dB")
    sep = replace(base, scheme="separate")
    print(f"\nseparate: Cdac1 = {sep.cdac1 * 1e15:.0f} fF, kT/C x"
          f"{ktc_factor(sep):.2f} ({10 * math.log10(ktc_factor(sep)):.1f} dB);"
          f" DC droop at 100 uA [P, M, N] = "
          f"{np.round(droop(sep) * 1e3, 2)} mV")


if __name__ == "__main__":
    main()
