v {xschem version=3.4.5 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
T {dsm: delta-sigma modulator} -340 -190 0 0 0.5 0.5 {}
T {integrator 1 (gain 1/4)} 0 -110 0 0 0.3 0.3 {layer=8}
T {integrator 2} 1060 -110 0 0 0.3 0.3 {layer=8}
T {1-bit quantizer} 1960 300 0 0 0.3 0.3 {layer=8}
T {DAC select} 1920 720 0 0 0.3 0.3 {layer=8}
T {clock phases} -100 1330 0 0 0.3 0.3 {layer=8}
T {chopper clock of OTA1} 360 1330 0 0 0.3 0.3 {layer=8}
N 590 140 590 220 {lab=s1p}
N 650 140 650 220 {lab=o1p}
N 590 680 590 760 {lab=s1n}
N 650 680 650 760 {lab=o1n}
N 1650 140 1650 220 {lab=s2p}
N 1710 140 1710 220 {lab=o2p}
N 1650 680 1650 760 {lab=s2n}
N 1710 680 1710 760 {lab=o2n}
N 40 0 130 0 {lab=a1p}
N 40 200 130 200 {lab=d1p}
N 40 200 40 290 {lab=d1p}
N 40 290 40 380 {lab=d1p}
N 40 900 130 900 {lab=a1n}
N 40 700 130 700 {lab=d1n}
N 40 610 40 700 {lab=d1n}
N 40 520 40 610 {lab=d1n}
N 1100 0 1190 0 {lab=a2p}
N 1100 200 1190 200 {lab=d2p}
N 1100 200 1100 290 {lab=d2p}
N 1100 290 1100 380 {lab=d2p}
N 1100 900 1190 900 {lab=a2n}
N 1100 700 1190 700 {lab=d2n}
N 1100 610 1100 700 {lab=d2n}
N 1100 520 1100 610 {lab=d2n}
N 190 0 290 0 {lab=b1p}
N 190 900 290 900 {lab=b1n}
N 1250 0 1350 0 {lab=b2p}
N 1250 900 1350 900 {lab=b2n}
N 190 0 230 0 {lab=b1p}
N 230 0 230 50 {lab=b1p}
N 190 900 230 900 {lab=b1n}
N 230 850 230 900 {lab=b1n}
N 1250 0 1290 0 {lab=b2p}
N 1290 0 1290 50 {lab=b2p}
N 1250 900 1290 900 {lab=b2n}
N 1290 850 1290 900 {lab=b2n}
N 2100 470 2160 470 {lab=qb}
N 2160 470 2160 510 {lab=qb}
N 440 760 590 760 {lab=s1n}
N 1500 760 1650 760 {lab=s2n}
N 1760 410 1940 410 {lab=o2p}
N 1760 490 1940 490 {lab=o2n}
N 370 80 440 80 {lab=s1p}
N 370 0 370 80 {lab=s1p}
N 1430 80 1500 80 {lab=s2p}
N 1430 0 1430 80 {lab=s2p}
N 190 0 190 200 {lab=b1p}
N 190 700 190 900 {lab=b1n}
N 1250 0 1250 200 {lab=b2p}
N 1250 700 1250 900 {lab=b2n}
N 590 80 590 140 {lab=s1p}
N 440 80 590 80 {lab=s1p}
N 390 760 440 760 {lab=s1n}
N 390 760 390 900 {lab=s1n}
N 370 900 390 900 {lab=s1n}
N 1650 80 1650 140 {lab=s2p}
N 1500 80 1650 80 {lab=s2p}
N 1450 760 1500 760 {lab=s2n}
N 1450 760 1450 900 {lab=s2n}
N 1430 900 1450 900 {lab=s2n}
N 540 220 590 220 {lab=s1p}
N 540 220 540 410 {lab=s1p}
N 650 220 700 220 {lab=o1p}
N 700 220 700 410 {lab=o1p}
N 540 680 590 680 {lab=s1n}
N 540 490 540 680 {lab=s1n}
N 650 680 700 680 {lab=o1n}
N 700 490 700 680 {lab=o1n}
N 1600 220 1650 220 {lab=s2p}
N 1600 220 1600 410 {lab=s2p}
N 1710 220 1760 220 {lab=o2p}
N 1760 220 1760 410 {lab=o2p}
N 1600 680 1650 680 {lab=s2n}
N 1600 490 1600 680 {lab=s2n}
N 1710 680 1760 680 {lab=o2n}
N 1760 490 1760 680 {lab=o2n}
N 40 -10 40 0 {lab=a1p}
N 190 -10 190 0 {lab=b1p}
N 40 190 40 200 {lab=d1p}
N 370 0 380 0 {lab=s1p}
N 650 130 650 140 {lab=o1p}
N 180 90 200 90 {lab=p1}
N 0 250 0 260 {lab=selpb}
N 0 340 0 350 {lab=selnb}
N 40 890 40 900 {lab=a1n}
N 190 690 190 700 {lab=b1n}
N 40 510 40 520 {lab=d1n}
N 440 750 440 760 {lab=s1n}
N 650 670 650 680 {lab=o1n}
N 0 660 0 670 {lab=p1db}
N 180 810 200 810 {lab=p1b}
N 0 570 0 580 {lab=selpb}
N 660 530 660 540 {lab=ctl1}
N 620 530 620 550 {lab=ibias}
N 610 360 610 370 {lab=cha}
N 630 350 630 370 {lab=chab}
N 670 370 690 370 {lab=chbb}
N 1100 -10 1100 0 {lab=a2p}
N 1250 -10 1250 0 {lab=b2p}
N 1100 190 1100 200 {lab=d2p}
N 1430 0 1440 0 {lab=s2p}
N 1710 130 1710 140 {lab=o2p}
N 1240 90 1260 90 {lab=p1}
N 1060 250 1060 260 {lab=selpb}
N 1060 340 1060 350 {lab=selnb}
N 1100 890 1100 900 {lab=a2n}
N 1250 690 1250 700 {lab=b2n}
N 1100 510 1100 520 {lab=d2n}
N 1500 750 1500 760 {lab=s2n}
N 1710 670 1710 680 {lab=o2n}
N 1060 660 1060 670 {lab=p1db}
N 1240 810 1260 810 {lab=p1b}
N 1060 570 1060 580 {lab=selpb}
N 1720 530 1720 540 {lab=ctl2}
N 1680 530 1680 550 {lab=ibias2}
N 2100 460 2100 470 {lab=qb}
C {iopin.sym} -340 -20 0 1 {name=p1 lab=vdd}
C {iopin.sym} -340 10 0 1 {name=p2 lab=vss}
C {ipin.sym} -340 40 0 0 {name=p3 lab=vinp}
C {ipin.sym} -340 70 0 0 {name=p4 lab=vinn}
C {ipin.sym} -340 100 0 0 {name=p5 lab=vrefp}
C {ipin.sym} -340 130 0 0 {name=p6 lab=vcm}
C {ipin.sym} -340 160 0 0 {name=p7 lab=vrefn}
C {ipin.sym} -340 190 0 0 {name=p8 lab=mod_clk}
C {opin.sym} 2320 -20 0 0 {name=p9 lab=bit}
C {ipin.sym} -340 220 0 0 {name=p10 lab=ibias}
C {ipin.sym} -340 250 0 0 {name=p11 lab=ibias2}
C {ipin.sym} -340 280 0 0 {name=p12 lab=fb}
C {clkgen.sym} 0 1180 0 0 {name=XG}
C {chopgen.sym} 420 1180 0 0 {name=XH}
C {capa.sym} 160 0 3 0 {name=Cs1p m=1 value=500.0f}
C {capa.sym} 160 200 3 0 {name=Cd1p m=1 value=375.0f}
C {capa.sym} 620 220 3 0 {name=Ci1p m=1 value=2000.0f}
C {res.sym} 620 140 3 0 {name=Rdc1p m=1 value=1e+11}
C {capa.sym} 440 110 0 0 {name=Cp1p m=1 value=80f}
C {tg.sym} 0 0 0 1 {name=XSin1p}
C {tg.sym} 0 200 0 1 {name=XSdr1p}
C {tg_s.sym} 230 90 1 0 {name=XSbv1p}
C {tg.sym} 330 0 0 0 {name=XSbs1p}
C {tg.sym} 0 290 0 1 {name=XSdp1p}
C {tg.sym} 0 380 0 1 {name=XSdn1p}
C {capa.sym} 160 900 3 0 {name=Cs1n m=1 value=500.0f}
C {capa.sym} 160 700 3 0 {name=Cd1n m=1 value=375.0f}
C {capa.sym} 620 680 3 0 {name=Ci1n m=1 value=2000.0f}
C {res.sym} 620 760 3 0 {name=Rdc1n m=1 value=1e+11}
C {capa.sym} 440 790 0 0 {name=Cp1n m=1 value=80f}
C {tg.sym} 0 900 0 1 {name=XSin1n}
C {tg.sym} 0 700 0 1 {name=XSdr1n}
C {tg_s.sym} 230 810 3 0 {name=XSbv1n}
C {tg.sym} 330 900 0 0 {name=XSbs1n}
C {tg.sym} 0 610 0 1 {name=XSdp1n}
C {tg.sym} 0 520 0 1 {name=XSdn1n}
C {tg.sym} -200 450 1 0 {name=XSsh1}
C {ota_fc.sym} 620 450 0 0 {name=XO1}
C {sc_cmfb.sym} 620 1030 0 0 {name=XC1}
C {capa.sym} 1220 0 3 0 {name=Cs2p m=1 value=125.0f}
C {capa.sym} 1220 200 3 0 {name=Cd2p m=1 value=46.875f}
C {capa.sym} 1680 220 3 0 {name=Ci2p m=1 value=500.0f}
C {res.sym} 1680 140 3 0 {name=Rdc2p m=1 value=1e+11}
C {capa.sym} 1500 110 0 0 {name=Cp2p m=1 value=20f}
C {tg.sym} 1060 0 0 1 {name=XSin2p}
C {tg.sym} 1060 200 0 1 {name=XSdr2p}
C {tg.sym} 1290 90 1 0 {name=XSbv2p}
C {tg.sym} 1390 0 0 0 {name=XSbs2p}
C {tg.sym} 1060 290 0 1 {name=XSdp2p}
C {tg.sym} 1060 380 0 1 {name=XSdn2p}
C {capa.sym} 1220 900 3 0 {name=Cs2n m=1 value=125.0f}
C {capa.sym} 1220 700 3 0 {name=Cd2n m=1 value=46.875f}
C {capa.sym} 1680 680 3 0 {name=Ci2n m=1 value=500.0f}
C {res.sym} 1680 760 3 0 {name=Rdc2n m=1 value=1e+11}
C {capa.sym} 1500 790 0 0 {name=Cp2n m=1 value=20f}
C {tg.sym} 1060 900 0 1 {name=XSin2n}
C {tg.sym} 1060 700 0 1 {name=XSdr2n}
C {tg.sym} 1290 810 3 0 {name=XSbv2n}
C {tg.sym} 1390 900 0 0 {name=XSbs2n}
C {tg.sym} 1060 610 0 1 {name=XSdp2n}
C {tg.sym} 1060 520 0 1 {name=XSdn2n}
C {tg.sym} 860 450 1 0 {name=XSsh2}
C {ota_fc2.sym} 1680 450 0 0 {name=XO2}
C {sc_cmfb2.sym} 1680 1030 0 0 {name=XC2}
C {cmp.sym} 2020 450 0 0 {name=XQ}
C {capa.sym} 2160 540 0 0 {name=Cqb m=1 value=20.0f}
C {dacsel.sym} 2020 800 0 0 {name=XDS}
C {vdd_tap.sym} 0 1060 0 0 {name=p13 lab=vdd}
C {vss_tap.sym} 0 1300 0 0 {name=p14 lab=vss}
C {lab_pin.sym} -120 1180 0 0 {name=p15 lab=mod_clk}
C {lab_pin.sym} 120 1100 0 1 {name=p16 lab=p1}
C {lab_pin.sym} 120 1120 0 1 {name=p17 lab=p1d}
C {lab_pin.sym} 120 1140 0 1 {name=p18 lab=p2}
C {lab_pin.sym} 120 1160 0 1 {name=p19 lab=p2d}
C {lab_pin.sym} 120 1180 0 1 {name=p20 lab=p1b}
C {lab_pin.sym} 120 1200 0 1 {name=p21 lab=p1db}
C {lab_pin.sym} 120 1220 0 1 {name=p22 lab=p2b}
C {lab_pin.sym} 120 1240 0 1 {name=p23 lab=p2db}
C {lab_pin.sym} 120 1260 0 1 {name=p24 lab=cmp_clk}
C {vdd_tap.sym} 420 1110 0 0 {name=p25 lab=vdd}
C {vss_tap.sym} 420 1250 0 0 {name=p26 lab=vss}
C {lab_pin.sym} 340 1180 0 0 {name=p27 lab=p2b}
C {lab_pin.sym} 500 1150 0 1 {name=p28 lab=cha}
C {lab_pin.sym} 500 1170 0 1 {name=p29 lab=chab}
C {lab_pin.sym} 500 1190 0 1 {name=p30 lab=chb}
C {lab_pin.sym} 500 1210 0 1 {name=p31 lab=chbb}
C {lab_pin.sym} 40 -10 0 1 {name=p32 lab=a1p}
C {lab_pin.sym} 190 -10 0 1 {name=p33 lab=b1p}
C {lab_pin.sym} 40 190 0 1 {name=p34 lab=d1p}
C {lab_pin.sym} 380 0 0 1 {name=p35 lab=s1p}
C {lab_pin.sym} 650 130 0 1 {name=p36 lab=o1p}
C {vss_tap.sym} 440 140 0 0 {name=p37 lab=vss}
C {lab_pin.sym} -40 0 0 0 {name=p38 lab=vinp}
C {lab_pin.sym} 0 30 0 0 {name=p39 lab=p1d}
C {lab_pin.sym} 0 -30 0 1 {name=p40 lab=p1db}
C {lab_pin.sym} -40 200 0 0 {name=p41 lab=vcm}
C {lab_pin.sym} 0 230 0 0 {name=p42 lab=p1d}
C {lab_pin.sym} 0 170 0 1 {name=p43 lab=p1db}
C {lab_pin.sym} 230 130 0 0 {name=p44 lab=vcm}
C {lab_pin.sym} 180 90 0 0 {name=p45 lab=p1}
C {lab_pin.sym} 260 90 0 1 {name=p46 lab=p1b}
C {lab_pin.sym} 330 30 0 0 {name=p47 lab=p2}
C {lab_pin.sym} 330 -30 0 0 {name=p48 lab=p2b}
C {lab_pin.sym} -40 290 0 0 {name=p49 lab=vrefp}
C {lab_pin.sym} 0 320 0 0 {name=p50 lab=selp}
C {lab_pin.sym} 0 250 0 0 {name=p51 lab=selpb}
C {lab_pin.sym} -40 380 0 0 {name=p52 lab=vrefn}
C {lab_pin.sym} 0 410 0 0 {name=p53 lab=seln}
C {lab_pin.sym} 0 340 0 0 {name=p54 lab=selnb}
C {lab_pin.sym} 40 890 0 1 {name=p55 lab=a1n}
C {lab_pin.sym} 190 690 0 1 {name=p56 lab=b1n}
C {lab_pin.sym} 40 510 0 1 {name=p57 lab=d1n}
C {lab_pin.sym} 440 750 0 0 {name=p58 lab=s1n}
C {lab_pin.sym} 650 670 0 1 {name=p59 lab=o1n}
C {vss_tap.sym} 440 820 0 0 {name=p60 lab=vss}
C {lab_pin.sym} -40 900 0 0 {name=p61 lab=vinn}
C {lab_pin.sym} 0 930 0 0 {name=p62 lab=p1d}
C {lab_pin.sym} 0 870 0 1 {name=p63 lab=p1db}
C {lab_pin.sym} -40 700 0 0 {name=p64 lab=vcm}
C {lab_pin.sym} 0 730 0 0 {name=p65 lab=p1d}
C {lab_pin.sym} 0 660 0 0 {name=p66 lab=p1db}
C {lab_pin.sym} 230 770 0 1 {name=p67 lab=vcm}
C {lab_pin.sym} 260 810 0 1 {name=p68 lab=p1}
C {lab_pin.sym} 180 810 0 0 {name=p69 lab=p1b}
C {lab_pin.sym} 330 930 0 0 {name=p70 lab=p2}
C {lab_pin.sym} 330 870 0 0 {name=p71 lab=p2b}
C {lab_pin.sym} -40 610 0 0 {name=p72 lab=vrefn}
C {lab_pin.sym} 0 640 0 0 {name=p73 lab=selp}
C {lab_pin.sym} 0 570 0 0 {name=p74 lab=selpb}
C {lab_pin.sym} -40 520 0 0 {name=p75 lab=vrefp}
C {lab_pin.sym} 0 550 0 0 {name=p76 lab=seln}
C {lab_pin.sym} 0 490 0 1 {name=p77 lab=selnb}
C {lab_pin.sym} -200 410 0 0 {name=p78 lab=a1p}
C {lab_pin.sym} -200 490 0 0 {name=p79 lab=a1n}
C {lab_pin.sym} -230 450 0 0 {name=p80 lab=p2d}
C {lab_pin.sym} -170 450 0 1 {name=p81 lab=p2db}
C {vdd_tap.sym} 590 370 0 0 {name=p82 lab=vdd}
C {vss_tap.sym} 590 530 0 0 {name=p83 lab=vss}
C {lab_pin.sym} 660 540 0 0 {name=p84 lab=ctl1}
C {lab_pin.sym} 620 550 0 0 {name=p85 lab=ibias}
C {lab_pin.sym} 610 360 0 1 {name=p86 lab=cha}
C {lab_pin.sym} 630 350 0 1 {name=p87 lab=chab}
C {lab_pin.sym} 650 370 0 1 {name=p88 lab=chb}
C {lab_pin.sym} 690 370 0 1 {name=p89 lab=chbb}
C {lab_pin.sym} 760 1010 0 1 {name=p90 lab=o1p}
C {lab_pin.sym} 760 1050 0 1 {name=p91 lab=o1n}
C {lab_pin.sym} 480 1010 0 0 {name=p92 lab=vcm}
C {lab_pin.sym} 480 1050 0 0 {name=p93 lab=ibias}
C {lab_pin.sym} 620 970 0 0 {name=p94 lab=ctl1}
C {lab_pin.sym} 540 1090 0 0 {name=p95 lab=p1}
C {lab_pin.sym} 590 1090 0 0 {name=p96 lab=p2}
C {lab_pin.sym} 640 1090 0 0 {name=p97 lab=p1b}
C {lab_pin.sym} 690 1090 0 0 {name=p98 lab=p2b}
C {vdd_tap.sym} 680 970 0 0 {name=p99 lab=vdd}
C {vss_tap.sym} 730 1090 0 0 {name=p100 lab=vss}
C {lab_pin.sym} 1100 -10 0 1 {name=p101 lab=a2p}
C {lab_pin.sym} 1250 -10 0 1 {name=p102 lab=b2p}
C {lab_pin.sym} 1100 190 0 1 {name=p103 lab=d2p}
C {lab_pin.sym} 1440 0 0 1 {name=p104 lab=s2p}
C {lab_pin.sym} 1710 130 0 1 {name=p105 lab=o2p}
C {vss_tap.sym} 1500 140 0 0 {name=p106 lab=vss}
C {lab_pin.sym} 1020 0 0 0 {name=p107 lab=o1p}
C {lab_pin.sym} 1060 30 0 0 {name=p108 lab=p1d}
C {lab_pin.sym} 1060 -30 0 1 {name=p109 lab=p1db}
C {lab_pin.sym} 1020 200 0 0 {name=p110 lab=vcm}
C {lab_pin.sym} 1060 230 0 0 {name=p111 lab=p1d}
C {lab_pin.sym} 1060 170 0 1 {name=p112 lab=p1db}
C {lab_pin.sym} 1290 130 0 0 {name=p113 lab=vcm}
C {lab_pin.sym} 1240 90 0 0 {name=p114 lab=p1}
C {lab_pin.sym} 1320 90 0 1 {name=p115 lab=p1b}
C {lab_pin.sym} 1390 30 0 0 {name=p116 lab=p2}
C {lab_pin.sym} 1390 -30 0 0 {name=p117 lab=p2b}
C {lab_pin.sym} 1020 290 0 0 {name=p118 lab=vrefp}
C {lab_pin.sym} 1060 320 0 0 {name=p119 lab=selp}
C {lab_pin.sym} 1060 250 0 0 {name=p120 lab=selpb}
C {lab_pin.sym} 1020 380 0 0 {name=p121 lab=vrefn}
C {lab_pin.sym} 1060 410 0 0 {name=p122 lab=seln}
C {lab_pin.sym} 1060 340 0 0 {name=p123 lab=selnb}
C {lab_pin.sym} 1100 890 0 1 {name=p124 lab=a2n}
C {lab_pin.sym} 1250 690 0 1 {name=p125 lab=b2n}
C {lab_pin.sym} 1100 510 0 1 {name=p126 lab=d2n}
C {lab_pin.sym} 1500 750 0 0 {name=p127 lab=s2n}
C {lab_pin.sym} 1710 670 0 1 {name=p128 lab=o2n}
C {vss_tap.sym} 1500 820 0 0 {name=p129 lab=vss}
C {lab_pin.sym} 1020 900 0 0 {name=p130 lab=o1n}
C {lab_pin.sym} 1060 930 0 0 {name=p131 lab=p1d}
C {lab_pin.sym} 1060 870 0 1 {name=p132 lab=p1db}
C {lab_pin.sym} 1020 700 0 0 {name=p133 lab=vcm}
C {lab_pin.sym} 1060 730 0 0 {name=p134 lab=p1d}
C {lab_pin.sym} 1060 660 0 0 {name=p135 lab=p1db}
C {lab_pin.sym} 1290 770 0 1 {name=p136 lab=vcm}
C {lab_pin.sym} 1320 810 0 1 {name=p137 lab=p1}
C {lab_pin.sym} 1240 810 0 0 {name=p138 lab=p1b}
C {lab_pin.sym} 1390 930 0 0 {name=p139 lab=p2}
C {lab_pin.sym} 1390 870 0 0 {name=p140 lab=p2b}
C {lab_pin.sym} 1020 610 0 0 {name=p141 lab=vrefn}
C {lab_pin.sym} 1060 640 0 0 {name=p142 lab=selp}
C {lab_pin.sym} 1060 570 0 0 {name=p143 lab=selpb}
C {lab_pin.sym} 1020 520 0 0 {name=p144 lab=vrefp}
C {lab_pin.sym} 1060 550 0 0 {name=p145 lab=seln}
C {lab_pin.sym} 1060 490 0 1 {name=p146 lab=selnb}
C {lab_pin.sym} 860 410 0 0 {name=p147 lab=a2p}
C {lab_pin.sym} 860 490 0 0 {name=p148 lab=a2n}
C {lab_pin.sym} 830 450 0 0 {name=p149 lab=p2d}
C {lab_pin.sym} 890 450 0 1 {name=p150 lab=p2db}
C {vdd_tap.sym} 1650 370 0 0 {name=p151 lab=vdd}
C {vss_tap.sym} 1650 530 0 0 {name=p152 lab=vss}
C {lab_pin.sym} 1720 540 0 0 {name=p153 lab=ctl2}
C {lab_pin.sym} 1680 550 0 0 {name=p154 lab=ibias2}
C {lab_pin.sym} 1820 1010 0 1 {name=p155 lab=o2p}
C {lab_pin.sym} 1820 1050 0 1 {name=p156 lab=o2n}
C {lab_pin.sym} 1540 1010 0 0 {name=p157 lab=vcm}
C {lab_pin.sym} 1540 1050 0 0 {name=p158 lab=ibias2}
C {lab_pin.sym} 1680 970 0 0 {name=p159 lab=ctl2}
C {lab_pin.sym} 1600 1090 0 0 {name=p160 lab=p1}
C {lab_pin.sym} 1650 1090 0 0 {name=p161 lab=p2}
C {lab_pin.sym} 1700 1090 0 0 {name=p162 lab=p1b}
C {lab_pin.sym} 1750 1090 0 0 {name=p163 lab=p2b}
C {vdd_tap.sym} 1740 970 0 0 {name=p164 lab=vdd}
C {vss_tap.sym} 1790 1090 0 0 {name=p165 lab=vss}
C {vdd_tap.sym} 2020 370 0 0 {name=p166 lab=vdd}
C {vss_tap.sym} 2020 530 0 0 {name=p167 lab=vss}
C {lab_pin.sym} 1940 450 0 0 {name=p168 lab=cmp_clk}
C {lab_pin.sym} 2100 430 0 1 {name=p169 lab=bit}
C {lab_pin.sym} 2100 460 0 1 {name=p170 lab=qb}
C {vss_tap.sym} 2160 570 0 0 {name=p171 lab=vss}
C {lab_pin.sym} 1920 780 0 0 {name=p172 lab=fb}
C {lab_pin.sym} 1920 820 0 0 {name=p173 lab=p2d}
C {lab_pin.sym} 2120 770 0 1 {name=p174 lab=selp}
C {lab_pin.sym} 2120 790 0 1 {name=p175 lab=selpb}
C {lab_pin.sym} 2120 810 0 1 {name=p176 lab=seln}
C {lab_pin.sym} 2120 830 0 1 {name=p177 lab=selnb}
