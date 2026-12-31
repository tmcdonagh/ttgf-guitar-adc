# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""Second-stage ESD protection of the guitar input ua[0].

    from esd import netlist, NAME, PORTS

ua[0] reaches only transistor gates (inbuf). The PDK's analog pad has primary diodes for the human
body model only and asks for more in that case, next to the gates: a poly resistor above 50 ohm
and a diode with a perimeter above 25 um against the charged device model
(gf180mcu_fd_io docs, "Analog signal cells"). Here: one unsalicided p+ poly resistor of about
210 ohm in series, then an N+ / P-substrate diode to VGND and a P+ / Nwell diode to VDPWR."""
NAME = "esdin"
PORTS = ("vdd", "vss", "pad", "in")
R_W, R_L = 5.0, 3.0                    # um, ppolyf_u (350 ohm / square)
STRIPS, D_W, D_L = 2, 1.2, 12.0        # each diode: strips of D_W x D_L um
AREA = STRIPS * D_W * D_L              # um^2
PERIMETER = STRIPS * 2 * (D_W + D_L)   # um


def netlist() -> str:
    d = f"area={AREA:.6g}p pj={PERIMETER:.6g}u"
    return "\n".join([f".subckt {NAME} " + " ".join(PORTS),
                      f"XR pad in vss ppolyf_u r_width={R_W}u r_length={R_L}u",
                      f"DN vss in diode_nd2ps_03v3 {d}", f"DP in vdd diode_pd2nw_03v3 {d}",
                      f".ends {NAME}", ""])
