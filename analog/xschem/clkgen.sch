v {xschem version=3.4.5 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
T {clkgen: non-overlapping clock phases} -140 -190 0 0 0.5 0.5 {}
T {non-overlap delay} 440 200 0 0 0.3 0.3 {layer=8}
T {advance delay: p1 before p1d} 800 350 0 0 0.3 0.3 {layer=8}
T {drivers: true and inverted phase leave together} 1060 -40 0 0 0.3 0.3 {layer=8}
N 860 290 930 290 {lab=ad1_0}
N 1010 290 1080 290 {lab=y1d}
N 860 690 930 690 {lab=ad2_0}
N 1010 690 1080 690 {lab=y2d}
N 360 120 440 120 {lab=n1}
N 360 520 440 520 {lab=n2}
N 520 120 600 120 {lab=no1_0}
N 520 520 600 520 {lab=no2_0}
N 190 100 280 100 {lab=ab}
N 1160 120 1260 120 {lab=z1}
N 1340 120 1440 120 {lab=zb1}
N 1160 290 1260 290 {lab=z1d}
N 1340 290 1440 290 {lab=zb1d}
N 1160 520 1260 520 {lab=z2}
N 1340 520 1440 520 {lab=zb2}
N 1160 690 1260 690 {lab=z2d}
N 1340 690 1440 690 {lab=zb2d}
N 40 200 110 200 {lab=a}
N 110 100 110 200 {lab=a}
N 680 120 780 120 {lab=y1}
N 780 0 780 120 {lab=y1}
N 780 0 780 290 {lab=y1}
N 1260 40 1260 120 {lab=z1}
N 1260 40 1440 40 {lab=z1}
N 1260 210 1260 290 {lab=z1d}
N 1260 210 1440 210 {lab=z1d}
N 1260 440 1260 520 {lab=z2}
N 1260 440 1440 440 {lab=z2}
N 1260 610 1260 690 {lab=z2d}
N 1260 610 1440 610 {lab=z2d}
N 680 520 780 520 {lab=y2}
N 780 520 780 690 {lab=y2}
N 40 190 40 200 {lab=a}
N 190 90 190 100 {lab=ab}
N 360 110 360 120 {lab=n1}
N 360 510 360 520 {lab=n2}
N 520 110 520 120 {lab=no1_0}
N 680 110 680 120 {lab=y1}
N 860 280 860 290 {lab=ad1_0}
N 1010 280 1010 290 {lab=y1d}
N 1160 110 1160 120 {lab=z1}
N 1340 110 1340 120 {lab=zb1}
N 1160 280 1160 290 {lab=z1d}
N 1340 280 1340 290 {lab=zb1d}
N 520 510 520 520 {lab=no2_0}
N 680 510 680 520 {lab=y2}
N 860 680 860 690 {lab=ad2_0}
N 1010 680 1010 690 {lab=y2d}
N 1160 510 1160 520 {lab=z2}
N 1340 510 1340 520 {lab=zb2}
N 1160 680 1160 690 {lab=z2d}
N 1340 680 1340 690 {lab=zb2d}
C {iopin.sym} -140 -20 0 1 {name=p1 lab=vdd}
C {iopin.sym} -140 10 0 1 {name=p2 lab=vss}
C {ipin.sym} -140 40 0 0 {name=p3 lab=mod_clk}
C {opin.sym} 1650 -20 0 0 {name=p4 lab=p1}
C {opin.sym} 1650 10 0 0 {name=p5 lab=p1d}
C {opin.sym} 1650 40 0 0 {name=p6 lab=p2}
C {opin.sym} 1650 70 0 0 {name=p7 lab=p2d}
C {opin.sym} 1650 100 0 0 {name=p8 lab=p1b}
C {opin.sym} 1650 130 0 0 {name=p9 lab=p1db}
C {opin.sym} 1650 160 0 0 {name=p10 lab=p2b}
C {opin.sym} 1650 190 0 0 {name=p11 lab=p2db}
C {opin.sym} 1650 220 0 0 {name=p12 lab=cmp_clk}
C {gf180mcu_fd_sc_mcu7t5v0__buf_2.sym} 0 200 0 0 {name=Xia}
C {gf180mcu_fd_sc_mcu7t5v0__inv_2.sym} 150 100 0 0 {name=Xib}
C {gf180mcu_fd_sc_mcu7t5v0__nor2_1.sym} 320 120 0 0 {name=Xn1}
C {gf180mcu_fd_sc_mcu7t5v0__nor2_1.sym} 320 520 0 0 {name=Xn2}
C {gf180mcu_fd_sc_mcu7t5v0__dlyb_1.sym} 480 120 0 0 {name=Xno10}
C {gf180mcu_fd_sc_mcu7t5v0__dlya_1.sym} 640 120 0 0 {name=Xno11}
C {gf180mcu_fd_sc_mcu7t5v0__dlya_1.sym} 820 290 0 0 {name=Xad10}
C {gf180mcu_fd_sc_mcu7t5v0__dlya_1.sym} 970 290 0 0 {name=Xad11}
C {gf180mcu_fd_sc_mcu7t5v0__buf_8.sym} 1120 120 0 0 {name=Xbuf1}
C {gf180mcu_fd_sc_mcu7t5v0__inv_8.sym} 1300 120 0 0 {name=Xpre1}
C {gf180mcu_fd_sc_mcu7t5v0__clkinv_16.sym} 1480 120 0 0 {name=Xdp1}
C {gf180mcu_fd_sc_mcu7t5v0__clkinv_16.sym} 1480 40 0 0 {name=Xdn1}
C {gf180mcu_fd_sc_mcu7t5v0__buf_8.sym} 1120 290 0 0 {name=Xbuf1d}
C {gf180mcu_fd_sc_mcu7t5v0__inv_8.sym} 1300 290 0 0 {name=Xpre1d}
C {gf180mcu_fd_sc_mcu7t5v0__clkinv_16.sym} 1480 290 0 0 {name=Xdp1d}
C {gf180mcu_fd_sc_mcu7t5v0__clkinv_16.sym} 1480 210 0 0 {name=Xdn1d}
C {gf180mcu_fd_sc_mcu7t5v0__dlyb_1.sym} 480 520 0 0 {name=Xno20}
C {gf180mcu_fd_sc_mcu7t5v0__dlya_1.sym} 640 520 0 0 {name=Xno21}
C {gf180mcu_fd_sc_mcu7t5v0__dlya_1.sym} 820 690 0 0 {name=Xad20}
C {gf180mcu_fd_sc_mcu7t5v0__dlya_1.sym} 970 690 0 0 {name=Xad21}
C {gf180mcu_fd_sc_mcu7t5v0__buf_8.sym} 1120 520 0 0 {name=Xbuf2}
C {gf180mcu_fd_sc_mcu7t5v0__inv_8.sym} 1300 520 0 0 {name=Xpre2}
C {gf180mcu_fd_sc_mcu7t5v0__clkinv_16.sym} 1480 520 0 0 {name=Xdp2}
C {gf180mcu_fd_sc_mcu7t5v0__clkinv_16.sym} 1480 440 0 0 {name=Xdn2}
C {gf180mcu_fd_sc_mcu7t5v0__buf_8.sym} 1120 690 0 0 {name=Xbuf2d}
C {gf180mcu_fd_sc_mcu7t5v0__inv_8.sym} 1300 690 0 0 {name=Xpre2d}
C {gf180mcu_fd_sc_mcu7t5v0__clkinv_16.sym} 1480 690 0 0 {name=Xdp2d}
C {gf180mcu_fd_sc_mcu7t5v0__clkinv_16.sym} 1480 610 0 0 {name=Xdn2d}
C {gf180mcu_fd_sc_mcu7t5v0__buf_2.sym} 820 0 0 0 {name=Xcc}
C {lab_pin.sym} -40 200 0 0 {name=p13 lab=mod_clk}
C {lab_pin.sym} 40 190 0 1 {name=p14 lab=a}
C {lab_pin.sym} 190 90 0 1 {name=p15 lab=ab}
C {lab_pin.sym} 280 140 0 0 {name=p16 lab=p2d}
C {lab_pin.sym} 360 110 0 1 {name=p17 lab=n1}
C {lab_pin.sym} 280 500 0 0 {name=p18 lab=a}
C {lab_pin.sym} 280 540 0 0 {name=p19 lab=p1d}
C {lab_pin.sym} 360 510 0 1 {name=p20 lab=n2}
C {lab_pin.sym} 520 110 0 1 {name=p21 lab=no1_0}
C {lab_pin.sym} 680 110 0 1 {name=p22 lab=y1}
C {lab_pin.sym} 860 280 0 1 {name=p23 lab=ad1_0}
C {lab_pin.sym} 1010 280 0 1 {name=p24 lab=y1d}
C {lab_pin.sym} 1080 120 0 0 {name=p25 lab=y1}
C {lab_pin.sym} 1160 110 0 1 {name=p26 lab=z1}
C {lab_pin.sym} 1340 110 0 1 {name=p27 lab=zb1}
C {lab_pin.sym} 1520 120 0 1 {name=p28 lab=p1}
C {lab_pin.sym} 1520 40 0 1 {name=p29 lab=p1b}
C {lab_pin.sym} 1160 280 0 1 {name=p30 lab=z1d}
C {lab_pin.sym} 1340 280 0 1 {name=p31 lab=zb1d}
C {lab_pin.sym} 1520 290 0 1 {name=p32 lab=p1d}
C {lab_pin.sym} 1520 210 0 1 {name=p33 lab=p1db}
C {lab_pin.sym} 520 510 0 1 {name=p34 lab=no2_0}
C {lab_pin.sym} 680 510 0 1 {name=p35 lab=y2}
C {lab_pin.sym} 860 680 0 1 {name=p36 lab=ad2_0}
C {lab_pin.sym} 1010 680 0 1 {name=p37 lab=y2d}
C {lab_pin.sym} 1080 520 0 0 {name=p38 lab=y2}
C {lab_pin.sym} 1160 510 0 1 {name=p39 lab=z2}
C {lab_pin.sym} 1340 510 0 1 {name=p40 lab=zb2}
C {lab_pin.sym} 1520 520 0 1 {name=p41 lab=p2}
C {lab_pin.sym} 1520 440 0 1 {name=p42 lab=p2b}
C {lab_pin.sym} 1160 680 0 1 {name=p43 lab=z2d}
C {lab_pin.sym} 1340 680 0 1 {name=p44 lab=zb2d}
C {lab_pin.sym} 1520 690 0 1 {name=p45 lab=p2d}
C {lab_pin.sym} 1520 610 0 1 {name=p46 lab=p2db}
C {lab_pin.sym} 860 0 0 1 {name=p47 lab=cmp_clk}
