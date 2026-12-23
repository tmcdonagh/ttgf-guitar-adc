v {xschem version=3.4.5 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
T {dacsel: feedback DAC select logic} -140 -220 0 0 0.5 0.5 {}
N 260 -20 360 -20 {lab=selpb}
N 260 180 360 180 {lab=selnb}
N 40 0 180 0 {lab=fbi}
N 40 200 180 200 {lab=fbb}
N -40 0 -40 200 {lab=fb}
N -40 -10 -40 0 {lab=fb}
N 40 -10 40 0 {lab=fbi}
N 40 190 40 200 {lab=fbb}
N 260 -30 260 -20 {lab=selpb}
N 260 170 260 180 {lab=selnb}
C {ipin.sym} -140 -50 0 0 {name=p1 lab=fb}
C {ipin.sym} -140 -20 0 0 {name=p2 lab=ph}
C {opin.sym} 570 -50 0 0 {name=p3 lab=selp}
C {opin.sym} 570 -20 0 0 {name=p4 lab=selpb}
C {opin.sym} 570 10 0 0 {name=p5 lab=seln}
C {opin.sym} 570 40 0 0 {name=p6 lab=selnb}
C {lab_pin.sym} -140 10 0 0 {name=p7 lab=vdd}
C {lab_pin.sym} -140 40 0 0 {name=p8 lab=vss}
C {gf180mcu_fd_sc_mcu7t5v0__buf_2.sym} 0 0 0 0 {name=Xbf}
C {gf180mcu_fd_sc_mcu7t5v0__inv_2.sym} 0 200 0 0 {name=Xif}
C {gf180mcu_fd_sc_mcu7t5v0__nand2_2.sym} 220 -20 0 0 {name=Xnp}
C {gf180mcu_fd_sc_mcu7t5v0__nand2_2.sym} 220 180 0 0 {name=Xnn}
C {gf180mcu_fd_sc_mcu7t5v0__clkinv_4.sym} 400 -20 0 0 {name=Xip}
C {gf180mcu_fd_sc_mcu7t5v0__clkinv_4.sym} 400 180 0 0 {name=Xin}
C {lab_pin.sym} -40 -10 0 0 {name=p9 lab=fb}
C {lab_pin.sym} 40 -10 0 1 {name=p10 lab=fbi}
C {lab_pin.sym} 40 190 0 1 {name=p11 lab=fbb}
C {lab_pin.sym} 180 -40 0 0 {name=p12 lab=ph}
C {lab_pin.sym} 260 -30 0 1 {name=p13 lab=selpb}
C {lab_pin.sym} 180 160 0 0 {name=p14 lab=ph}
C {lab_pin.sym} 260 170 0 1 {name=p15 lab=selnb}
C {lab_pin.sym} 440 -20 0 1 {name=p16 lab=selp}
C {lab_pin.sym} 440 180 0 1 {name=p17 lab=seln}
