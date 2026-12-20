v {xschem version=3.4.5 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
T {refs: reference ladder} -138 -224 0 0 0.5 0.5 {}
T {ladder 3:8:8:3} -60 -100 0 0 0.3 0.3 {layer=8}
T {VCM divider} 560 -100 0 0 0.3 0.3 {layer=8}
T {MOS decoupling} 900 0 0 0 0.3 0.3 {layer=8}
N 0 30 0 70 {lab=l0_1}
N 0 130 0 170 {lab=l0_2}
N 0 230 0 270 {lab=vrefp}
N 0 330 0 370 {lab=l1_1}
N 0 430 0 470 {lab=l1_2}
N 0 530 0 570 {lab=l1_3}
N 0 630 0 670 {lab=l1_4}
N 0 730 0 770 {lab=l1_5}
N 0 830 0 870 {lab=l1_6}
N 0 930 0 970 {lab=l1_7}
N 240 30 240 70 {lab=l2_1}
N 240 130 240 170 {lab=l2_2}
N 240 230 240 270 {lab=l2_3}
N 240 330 240 370 {lab=l2_4}
N 240 430 240 470 {lab=l2_5}
N 240 530 240 570 {lab=l2_6}
N 240 630 240 670 {lab=l2_7}
N 240 730 240 770 {lab=vrefn}
N 240 830 240 870 {lab=l3_1}
N 240 930 240 970 {lab=l3_2}
N 600 30 600 70 {lab=d1}
N 600 130 600 170 {lab=d2}
N 600 230 600 270 {lab=d3}
N 600 330 600 370 {lab=dm}
N 600 430 600 470 {lab=d5}
N 600 530 600 570 {lab=d6}
N 600 630 600 670 {lab=d7}
N 800 390 800 430 {lab=vcm_pad}
N -20 30 0 30 {lab=l0_1}
N -20 130 0 130 {lab=l0_2}
N -20 230 0 230 {lab=vrefp}
N -20 330 0 330 {lab=l1_1}
N -20 430 0 430 {lab=l1_2}
N -20 530 0 530 {lab=l1_3}
N -20 630 0 630 {lab=l1_4}
N -20 730 0 730 {lab=l1_5}
N -20 830 0 830 {lab=l1_6}
N -20 930 0 930 {lab=l1_7}
N 0 1030 0 1040 {lab=lm}
N 240 -40 240 -30 {lab=lm}
N 220 30 240 30 {lab=l2_1}
N 220 130 240 130 {lab=l2_2}
N 220 230 240 230 {lab=l2_3}
N 220 330 240 330 {lab=l2_4}
N 220 430 240 430 {lab=l2_5}
N 220 530 240 530 {lab=l2_6}
N 220 630 240 630 {lab=l2_7}
N 220 730 240 730 {lab=vrefn}
N 220 830 240 830 {lab=l3_1}
N 220 930 240 930 {lab=l3_2}
N 580 30 600 30 {lab=d1}
N 580 130 600 130 {lab=d2}
N 580 230 600 230 {lab=d3}
N 580 330 600 330 {lab=dm}
N 580 430 600 430 {lab=d5}
N 580 530 600 530 {lab=d6}
N 580 630 600 630 {lab=d7}
N 800 320 800 330 {lab=dm}
N 780 390 800 390 {lab=vcm_pad}
N 800 490 800 500 {lab=vcm}
C {iopin.sym} -140 -50 0 1 {name=p1 lab=vdd}
C {iopin.sym} -140 -20 0 1 {name=p2 lab=vss}
C {opin.sym} 1210 -50 0 0 {name=p3 lab=vrefp}
C {opin.sym} 1210 -20 0 0 {name=p4 lab=vcm}
C {opin.sym} 1210 10 0 0 {name=p5 lab=vrefn}
C {ipin.sym} -140 10 0 0 {name=p6 lab=vcm_pad}
C {symbols/ppolyf_u_1k.sym} 0 0 2 1 {name=R0 spiceprefix=X model=ppolyf_u_1k m=1 L=2.785u W=2.0u}
C {symbols/ppolyf_u_1k.sym} 0 100 2 1 {name=R1 spiceprefix=X model=ppolyf_u_1k m=1 L=2.785u W=2.0u}
C {symbols/ppolyf_u_1k.sym} 0 200 2 1 {name=R2 spiceprefix=X model=ppolyf_u_1k m=1 L=2.785u W=2.0u}
C {symbols/ppolyf_u_1k.sym} 0 300 2 1 {name=R3 spiceprefix=X model=ppolyf_u_1k m=1 L=2.785u W=2.0u}
C {symbols/ppolyf_u_1k.sym} 0 400 2 1 {name=R4 spiceprefix=X model=ppolyf_u_1k m=1 L=2.785u W=2.0u}
C {symbols/ppolyf_u_1k.sym} 0 500 2 1 {name=R5 spiceprefix=X model=ppolyf_u_1k m=1 L=2.785u W=2.0u}
C {symbols/ppolyf_u_1k.sym} 0 600 2 1 {name=R6 spiceprefix=X model=ppolyf_u_1k m=1 L=2.785u W=2.0u}
C {symbols/ppolyf_u_1k.sym} 0 700 2 1 {name=R7 spiceprefix=X model=ppolyf_u_1k m=1 L=2.785u W=2.0u}
C {symbols/ppolyf_u_1k.sym} 0 800 2 1 {name=R8 spiceprefix=X model=ppolyf_u_1k m=1 L=2.785u W=2.0u}
C {symbols/ppolyf_u_1k.sym} 0 900 2 1 {name=R9 spiceprefix=X model=ppolyf_u_1k m=1 L=2.785u W=2.0u}
C {symbols/ppolyf_u_1k.sym} 0 1000 2 1 {name=R10 spiceprefix=X model=ppolyf_u_1k m=1 L=2.785u W=2.0u}
C {symbols/ppolyf_u_1k.sym} 240 0 2 1 {name=R11 spiceprefix=X model=ppolyf_u_1k m=1 L=2.785u W=2.0u}
C {symbols/ppolyf_u_1k.sym} 240 100 2 1 {name=R12 spiceprefix=X model=ppolyf_u_1k m=1 L=2.785u W=2.0u}
C {symbols/ppolyf_u_1k.sym} 240 200 2 1 {name=R13 spiceprefix=X model=ppolyf_u_1k m=1 L=2.785u W=2.0u}
C {symbols/ppolyf_u_1k.sym} 240 300 2 1 {name=R14 spiceprefix=X model=ppolyf_u_1k m=1 L=2.785u W=2.0u}
C {symbols/ppolyf_u_1k.sym} 240 400 2 1 {name=R15 spiceprefix=X model=ppolyf_u_1k m=1 L=2.785u W=2.0u}
C {symbols/ppolyf_u_1k.sym} 240 500 2 1 {name=R16 spiceprefix=X model=ppolyf_u_1k m=1 L=2.785u W=2.0u}
C {symbols/ppolyf_u_1k.sym} 240 600 2 1 {name=R17 spiceprefix=X model=ppolyf_u_1k m=1 L=2.785u W=2.0u}
C {symbols/ppolyf_u_1k.sym} 240 700 2 1 {name=R18 spiceprefix=X model=ppolyf_u_1k m=1 L=2.785u W=2.0u}
C {symbols/ppolyf_u_1k.sym} 240 800 2 1 {name=R19 spiceprefix=X model=ppolyf_u_1k m=1 L=2.785u W=2.0u}
C {symbols/ppolyf_u_1k.sym} 240 900 2 1 {name=R20 spiceprefix=X model=ppolyf_u_1k m=1 L=2.785u W=2.0u}
C {symbols/ppolyf_u_1k.sym} 240 1000 2 1 {name=R21 spiceprefix=X model=ppolyf_u_1k m=1 L=2.785u W=2.0u}
C {symbols/ppolyf_u_1k.sym} 600 0 2 1 {name=D0 spiceprefix=X model=ppolyf_u_1k m=1 L=24.1u W=1.0u}
C {symbols/ppolyf_u_1k.sym} 600 100 2 1 {name=D1 spiceprefix=X model=ppolyf_u_1k m=1 L=24.1u W=1.0u}
C {symbols/ppolyf_u_1k.sym} 600 200 2 1 {name=D2 spiceprefix=X model=ppolyf_u_1k m=1 L=24.1u W=1.0u}
C {symbols/ppolyf_u_1k.sym} 600 300 2 1 {name=D3 spiceprefix=X model=ppolyf_u_1k m=1 L=24.1u W=1.0u}
C {symbols/ppolyf_u_1k.sym} 600 400 2 1 {name=D4 spiceprefix=X model=ppolyf_u_1k m=1 L=24.1u W=1.0u}
C {symbols/ppolyf_u_1k.sym} 600 500 2 1 {name=D5 spiceprefix=X model=ppolyf_u_1k m=1 L=24.1u W=1.0u}
C {symbols/ppolyf_u_1k.sym} 600 600 2 1 {name=D6 spiceprefix=X model=ppolyf_u_1k m=1 L=24.1u W=1.0u}
C {symbols/ppolyf_u_1k.sym} 600 700 2 1 {name=D7 spiceprefix=X model=ppolyf_u_1k m=1 L=24.1u W=1.0u}
C {symbols/ppolyf_u_1k.sym} 800 360 2 1 {name=RPADL spiceprefix=X model=ppolyf_u_1k m=1 L=1.0u W=2.35u}
C {symbols/ppolyf_u_1k.sym} 800 460 0 0 {name=RPADV spiceprefix=X model=ppolyf_u_1k m=1 L=1.0u W=2.35u}
C {refs_cdiff.sym} 1000 100 0 0 {name=XCD}
C {refs_cvcm.sym} 1000 400 0 0 {name=XCV}
C {vdd_tap.sym} 0 -30 0 0 {name=p7 lab=vdd}
C {lab_pin.sym} -20 30 0 0 {name=p8 lab=l0_1}
C {bulk.sym} -20 0 0 1 {name=p9 lab=vss}
C {lab_pin.sym} -20 130 0 0 {name=p10 lab=l0_2}
C {bulk.sym} -20 100 0 1 {name=p11 lab=vss}
C {lab_pin.sym} -20 230 0 0 {name=p12 lab=vrefp}
C {bulk.sym} -20 200 0 1 {name=p13 lab=vss}
C {lab_pin.sym} -20 330 0 0 {name=p14 lab=l1_1}
C {bulk.sym} -20 300 0 1 {name=p15 lab=vss}
C {lab_pin.sym} -20 430 0 0 {name=p16 lab=l1_2}
C {bulk.sym} -20 400 0 1 {name=p17 lab=vss}
C {lab_pin.sym} -20 530 0 0 {name=p18 lab=l1_3}
C {bulk.sym} -20 500 0 1 {name=p19 lab=vss}
C {lab_pin.sym} -20 630 0 0 {name=p20 lab=l1_4}
C {bulk.sym} -20 600 0 1 {name=p21 lab=vss}
C {lab_pin.sym} -20 730 0 0 {name=p22 lab=l1_5}
C {bulk.sym} -20 700 0 1 {name=p23 lab=vss}
C {lab_pin.sym} -20 830 0 0 {name=p24 lab=l1_6}
C {bulk.sym} -20 800 0 1 {name=p25 lab=vss}
C {lab_pin.sym} -20 930 0 0 {name=p26 lab=l1_7}
C {bulk.sym} -20 900 0 1 {name=p27 lab=vss}
C {lab_pin.sym} 0 1040 0 0 {name=p28 lab=lm}
C {bulk.sym} -20 1000 0 1 {name=p29 lab=vss}
C {lab_pin.sym} 240 -40 0 0 {name=p30 lab=lm}
C {lab_pin.sym} 220 30 0 0 {name=p31 lab=l2_1}
C {bulk.sym} 220 0 0 1 {name=p32 lab=vss}
C {lab_pin.sym} 220 130 0 0 {name=p33 lab=l2_2}
C {bulk.sym} 220 100 0 1 {name=p34 lab=vss}
C {lab_pin.sym} 220 230 0 0 {name=p35 lab=l2_3}
C {bulk.sym} 220 200 0 1 {name=p36 lab=vss}
C {lab_pin.sym} 220 330 0 0 {name=p37 lab=l2_4}
C {bulk.sym} 220 300 0 1 {name=p38 lab=vss}
C {lab_pin.sym} 220 430 0 0 {name=p39 lab=l2_5}
C {bulk.sym} 220 400 0 1 {name=p40 lab=vss}
C {lab_pin.sym} 220 530 0 0 {name=p41 lab=l2_6}
C {bulk.sym} 220 500 0 1 {name=p42 lab=vss}
C {lab_pin.sym} 220 630 0 0 {name=p43 lab=l2_7}
C {bulk.sym} 220 600 0 1 {name=p44 lab=vss}
C {lab_pin.sym} 220 730 0 0 {name=p45 lab=vrefn}
C {bulk.sym} 220 700 0 1 {name=p46 lab=vss}
C {lab_pin.sym} 220 830 0 0 {name=p47 lab=l3_1}
C {bulk.sym} 220 800 0 1 {name=p48 lab=vss}
C {lab_pin.sym} 220 930 0 0 {name=p49 lab=l3_2}
C {bulk.sym} 220 900 0 1 {name=p50 lab=vss}
C {vss_tap.sym} 240 1030 0 0 {name=p51 lab=vss}
C {bulk.sym} 220 1000 0 1 {name=p52 lab=vss}
C {vdd_tap.sym} 600 -30 0 0 {name=p53 lab=vdd}
C {lab_pin.sym} 580 30 0 0 {name=p54 lab=d1}
C {bulk.sym} 580 0 0 1 {name=p55 lab=vss}
C {lab_pin.sym} 580 130 0 0 {name=p56 lab=d2}
C {bulk.sym} 580 100 0 1 {name=p57 lab=vss}
C {lab_pin.sym} 580 230 0 0 {name=p58 lab=d3}
C {bulk.sym} 580 200 0 1 {name=p59 lab=vss}
C {lab_pin.sym} 580 330 0 0 {name=p60 lab=dm}
C {bulk.sym} 580 300 0 1 {name=p61 lab=vss}
C {lab_pin.sym} 580 430 0 0 {name=p62 lab=d5}
C {bulk.sym} 580 400 0 1 {name=p63 lab=vss}
C {lab_pin.sym} 580 530 0 0 {name=p64 lab=d6}
C {bulk.sym} 580 500 0 1 {name=p65 lab=vss}
C {lab_pin.sym} 580 630 0 0 {name=p66 lab=d7}
C {bulk.sym} 580 600 0 1 {name=p67 lab=vss}
C {vss_tap.sym} 600 730 0 0 {name=p68 lab=vss}
C {bulk.sym} 580 700 0 1 {name=p69 lab=vss}
C {lab_pin.sym} 800 320 0 0 {name=p70 lab=dm}
C {lab_pin.sym} 780 390 0 0 {name=p71 lab=vcm_pad}
C {bulk.sym} 780 360 0 1 {name=p72 lab=vss}
C {lab_pin.sym} 800 500 0 0 {name=p73 lab=vcm}
C {bulk.sym} 780 460 0 1 {name=p74 lab=vss}
C {lab_pin.sym} 1000 50 0 0 {name=p75 lab=vrefp}
C {lab_pin.sym} 1000 150 0 0 {name=p76 lab=vrefn}
C {lab_pin.sym} 920 100 0 0 {name=p77 lab=vss}
C {lab_pin.sym} 1000 350 0 0 {name=p78 lab=vcm}
C {vss_tap.sym} 1000 450 0 0 {name=p79 lab=vss}
