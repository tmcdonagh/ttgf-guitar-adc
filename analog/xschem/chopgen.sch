v {xschem version=3.4.5 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
T {chopgen: chopper clock of OTA1} -150 -210 0 0 0.5 0.5 {}
T {p2b / 2} -60 260 0 0 0.3 0.3 {layer=8}
T {cha and chb never overlap} 160 320 0 0 0.3 0.3 {layer=8}
N 260 0 340 0 {lab=na}
N 260 200 340 200 {lab=nb}
N 50 -20 180 -20 {lab=q}
N 420 0 500 0 {lab=cha}
N 500 0 500 60 {lab=cha}
N 420 200 500 200 {lab=chb}
N 500 200 500 260 {lab=chb}
N 40 140 180 140 {lab=qb}
N 180 140 180 180 {lab=qb}
N 50 -30 50 -20 {lab=q}
N 40 130 40 140 {lab=qb}
N 260 -10 260 0 {lab=na}
N 260 190 260 200 {lab=nb}
N 420 -10 420 0 {lab=cha}
N 420 190 420 200 {lab=chb}
C {iopin.sym} -150 -40 0 1 {name=p1 lab=vdd}
C {iopin.sym} -150 -10 0 1 {name=p2 lab=vss}
C {ipin.sym} -150 20 0 0 {name=p3 lab=p2b}
C {opin.sym} 710 -40 0 0 {name=p4 lab=cha}
C {opin.sym} 710 -10 0 0 {name=p5 lab=chab}
C {opin.sym} 710 20 0 0 {name=p6 lab=chb}
C {opin.sym} 710 50 0 0 {name=p7 lab=chbb}
C {gf180mcu_fd_sc_mcu7t5v0__dffq_1.sym} 0 0 0 0 {name=Xff}
C {gf180mcu_fd_sc_mcu7t5v0__inv_2.sym} 0 140 0 0 {name=Xiq}
C {gf180mcu_fd_sc_mcu7t5v0__nor2_1.sym} 220 0 0 0 {name=Xna}
C {gf180mcu_fd_sc_mcu7t5v0__nor2_1.sym} 220 200 0 0 {name=Xnb}
C {gf180mcu_fd_sc_mcu7t5v0__buf_2.sym} 380 0 0 0 {name=Xba}
C {gf180mcu_fd_sc_mcu7t5v0__buf_2.sym} 380 200 0 0 {name=Xbb}
C {gf180mcu_fd_sc_mcu7t5v0__inv_2.sym} 540 60 0 0 {name=Xia}
C {gf180mcu_fd_sc_mcu7t5v0__inv_2.sym} 540 260 0 0 {name=Xib}
C {lab_pin.sym} -50 -20 0 0 {name=p8 lab=qb}
C {lab_pin.sym} -50 20 0 0 {name=p9 lab=p2b}
C {lab_pin.sym} 50 -30 0 1 {name=p10 lab=q}
C {lab_pin.sym} -40 140 0 0 {name=p11 lab=q}
C {lab_pin.sym} 40 130 0 1 {name=p12 lab=qb}
C {lab_pin.sym} 180 20 0 0 {name=p13 lab=chb}
C {lab_pin.sym} 260 -10 0 1 {name=p14 lab=na}
C {lab_pin.sym} 180 220 0 0 {name=p15 lab=cha}
C {lab_pin.sym} 260 190 0 1 {name=p16 lab=nb}
C {lab_pin.sym} 420 -10 0 1 {name=p17 lab=cha}
C {lab_pin.sym} 420 190 0 1 {name=p18 lab=chb}
C {lab_pin.sym} 580 60 0 1 {name=p19 lab=chab}
C {lab_pin.sym} 580 260 0 1 {name=p20 lab=chbb}
