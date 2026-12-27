v {xschem version=3.4.5 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
T {ota_fc: OTA1: folded cascode, chopped} -138 -224 0 0 0.5 0.5 {}
T {bias input and legs: vbn, vcn, vcp} 0 520 0 0 0.3 0.3 {layer=8}
T {tail and input pair} 760 200 0 0 0.3 0.3 {layer=8}
T {input chopper (parked: gp = inp, gn = inn)} 720 520 0 0 0.3 0.3 {layer=8}
T {folded cascode, a chopper between the sources and the cascodes} 1460 780 0 0 0.3 0.3 {layer=8}
N 20 -30 20 0 {lab=vdd}
N 900 -30 900 0 {lab=vdd}
N 770 110 770 140 {lab=tail}
N 990 110 990 140 {lab=tail}
N 1640 680 1640 710 {lab=vss}
N 2120 680 2120 710 {lab=vss}
N 1520 -30 1520 0 {lab=vdd}
N 1760 -30 1760 0 {lab=vdd}
N 2000 -30 2000 0 {lab=vdd}
N 2240 -30 2240 0 {lab=vdd}
N 220 -30 220 0 {lab=vdd}
N 220 440 220 470 {lab=vss}
N 420 -30 420 0 {lab=vdd}
N 420 440 420 470 {lab=vss}
N 620 440 620 470 {lab=vss}
N 620 -30 620 0 {lab=vdd}
N 1520 30 1520 100 {lab=c1}
N 2240 30 2240 100 {lab=c2}
N 1640 290 1640 390 {lab=outn}
N 2120 290 2120 390 {lab=outp}
N 180 410 220 410 {lab=vbn}
N 180 410 180 440 {lab=vbn}
N 380 410 420 410 {lab=vcn}
N 380 410 380 440 {lab=vcn}
N 580 30 620 30 {lab=vcp}
N 580 0 580 30 {lab=vcp}
N 900 30 990 30 {lab=tail}
N 990 30 990 110 {lab=tail}
N 770 110 990 110 {lab=tail}
N 1520 450 1640 450 {lab=e1}
N 1520 450 1520 520 {lab=e1}
N 1640 450 1760 450 {lab=e1}
N 1760 450 1760 520 {lab=e1}
N 2120 450 2240 450 {lab=e2}
N 2240 450 2240 520 {lab=e2}
N 2000 450 2120 450 {lab=e2}
N 2000 450 2000 520 {lab=e2}
N 1520 230 1640 230 {lab=h1}
N 1520 160 1520 230 {lab=h1}
N 1640 230 1760 230 {lab=h1}
N 1760 160 1760 230 {lab=h1}
N 2120 230 2240 230 {lab=h2}
N 2240 160 2240 230 {lab=h2}
N 2000 230 2120 230 {lab=h2}
N 2000 160 2000 230 {lab=h2}
N 1520 30 1760 30 {lab=c1}
N 2000 30 2240 30 {lab=c2}
N 220 30 220 410 {lab=vbn}
N 420 30 420 410 {lab=vcn}
N 620 30 620 410 {lab=vcp}
N 180 400 180 440 {lab=vbn}
N 180 400 580 400 {lab=vbn}
N 580 400 580 440 {lab=vbn}
N 20 30 20 40 {lab=ibias}
N 770 100 770 110 {lab=tail}
N 770 170 770 180 {lab=f1}
N 990 170 990 180 {lab=f2}
N 1640 640 1640 650 {lab=f1}
N 2120 640 2120 650 {lab=f2}
N 1640 390 1650 390 {lab=outn}
N 1520 520 1530 520 {lab=e1}
N 2120 390 2130 390 {lab=outp}
N 2000 520 2010 520 {lab=e2}
N 1520 100 1530 100 {lab=c1}
N 2000 30 2000 40 {lab=c2}
N 1640 220 1640 230 {lab=h1}
N 2120 220 2120 230 {lab=h2}
N 170 440 180 440 {lab=vbn}
N 370 440 380 440 {lab=vcn}
N 580 -10 580 0 {lab=vcp}
N 780 280 780 290 {lab=gp}
N 780 350 780 360 {lab=inp}
N 940 280 940 290 {lab=gn}
N 900 300 900 320 {lab=cha}
N 940 350 940 360 {lab=inn}
N 1100 280 1100 290 {lab=gn}
N 1060 300 1060 320 {lab=chb}
N 1100 350 1100 360 {lab=inp}
N 1260 280 1260 290 {lab=gp}
N 1220 300 1220 320 {lab=chb}
N 1260 350 1260 360 {lab=inn}
N 780 470 780 480 {lab=gp}
N 740 420 740 440 {lab=chab}
N 780 400 780 410 {lab=inp}
N 940 470 940 480 {lab=gn}
N 900 420 900 440 {lab=chab}
N 940 400 940 410 {lab=inn}
N 1100 470 1100 480 {lab=gn}
N 1060 420 1060 440 {lab=chbb}
N 1100 400 1100 410 {lab=inp}
N 1260 470 1260 480 {lab=gp}
N 1220 420 1220 440 {lab=chbb}
N 1260 400 1260 410 {lab=inn}
N 1520 580 1520 590 {lab=f1}
N 2240 580 2240 590 {lab=f2}
N 2000 580 2000 590 {lab=f1}
N 1760 580 1760 590 {lab=f2}
N 2000 90 2000 100 {lab=c1}
N 1760 90 1760 100 {lab=c2}
C {iopin.sym} -140 -50 0 1 {name=p1 lab=vdd}
C {iopin.sym} -140 -20 0 1 {name=p2 lab=vss}
C {ipin.sym} -140 10 0 0 {name=p3 lab=inp}
C {ipin.sym} -140 40 0 0 {name=p4 lab=inn}
C {opin.sym} 2400 -50 0 0 {name=p5 lab=outp}
C {opin.sym} 2400 -20 0 0 {name=p6 lab=outn}
C {ipin.sym} -140 70 0 0 {name=p7 lab=cmfb_ctl}
C {ipin.sym} -140 100 0 0 {name=p8 lab=ibias}
C {ipin.sym} -140 130 0 0 {name=p9 lab=cha}
C {ipin.sym} -140 160 0 0 {name=p10 lab=chab}
C {ipin.sym} -140 190 0 0 {name=p11 lab=chb}
C {ipin.sym} -140 220 0 0 {name=p12 lab=chbb}
C {symbols/pfet_03v3.sym} 0 0 0 0 {name=PD spiceprefix=X model=pfet_03v3 m=32 L=1u W=4.71u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=1.696p as=1.696p pd=5.43u ps=5.43u}
C {symbols/pfet_03v3.sym} 880 0 0 0 {name=PT spiceprefix=X model=pfet_03v3 m=48 L=1u W=4.71u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=1.696p as=1.696p pd=5.43u ps=5.43u}
C {symbols/pfet_03v3.sym} 750 140 0 0 {name=P1 spiceprefix=X model=pfet_03v3 m=4 L=0.5u W=14.12u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=5.085p as=5.085p pd=14.85u ps=14.85u}
C {symbols/pfet_03v3.sym} 1010 140 0 1 {name=P2 spiceprefix=X model=pfet_03v3 m=4 L=0.5u W=14.12u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=5.085p as=5.085p pd=14.85u ps=14.85u}
C {symbols/nfet_03v3.sym} 1620 680 0 0 {name=N1 spiceprefix=X model=nfet_03v3 m=52 L=4u W=2.91u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=1.048p as=1.048p pd=3.63u ps=3.63u}
C {symbols/nfet_03v3.sym} 2100 680 0 0 {name=N2 spiceprefix=X model=nfet_03v3 m=52 L=4u W=2.91u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=1.048p as=1.048p pd=3.63u ps=3.63u}
C {symbols/nfet_03v3.sym} 1620 420 0 0 {name=N3 spiceprefix=X model=nfet_03v3 m=4 L=0.5u W=12.5u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=4.5p as=4.5p pd=13.22u ps=13.22u}
C {symbols/nfet_03v3.sym} 2100 420 0 0 {name=N4 spiceprefix=X model=nfet_03v3 m=4 L=0.5u W=12.5u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=4.5p as=4.5p pd=13.22u ps=13.22u}
C {symbols/pfet_03v3.sym} 1500 0 0 0 {name=P5a spiceprefix=X model=pfet_03v3 m=16 L=1u W=4.993u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=1.797p as=1.797p pd=5.713u ps=5.713u}
C {symbols/pfet_03v3.sym} 1740 0 0 0 {name=P5b spiceprefix=X model=pfet_03v3 m=12 L=1u W=4.993u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=1.797p as=1.797p pd=5.713u ps=5.713u}
C {symbols/pfet_03v3.sym} 1980 0 0 0 {name=P6a spiceprefix=X model=pfet_03v3 m=16 L=1u W=4.993u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=1.797p as=1.797p pd=5.713u ps=5.713u}
C {symbols/pfet_03v3.sym} 2220 0 0 0 {name=P6b spiceprefix=X model=pfet_03v3 m=12 L=1u W=4.993u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=1.797p as=1.797p pd=5.713u ps=5.713u}
C {symbols/pfet_03v3.sym} 1620 260 0 0 {name=P7 spiceprefix=X model=pfet_03v3 m=4 L=0.5u W=22.5u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=8.1p as=8.1p pd=23.22u ps=23.22u}
C {symbols/pfet_03v3.sym} 2100 260 0 0 {name=P8 spiceprefix=X model=pfet_03v3 m=4 L=0.5u W=22.5u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=8.1p as=8.1p pd=23.22u ps=23.22u}
C {symbols/pfet_03v3.sym} 200 0 0 0 {name=PL1 spiceprefix=X model=pfet_03v3 m=4 L=1u W=4.71u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=1.696p as=1.696p pd=5.43u ps=5.43u}
C {symbols/nfet_03v3.sym} 200 440 0 0 {name=NB spiceprefix=X model=nfet_03v3 m=4 L=4u W=2.91u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=1.048p as=1.048p pd=3.63u ps=3.63u}
C {symbols/pfet_03v3.sym} 400 0 0 0 {name=PL2 spiceprefix=X model=pfet_03v3 m=4 L=1u W=4.71u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=1.696p as=1.696p pd=5.43u ps=5.43u}
C {symbols/nfet_03v3.sym} 400 440 0 0 {name=NC spiceprefix=X model=nfet_03v3 m=1 L=0.5u W=0.4u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0.144p as=0.144p pd=1.12u ps=1.12u}
C {symbols/nfet_03v3.sym} 600 440 0 0 {name=NL3 spiceprefix=X model=nfet_03v3 m=4 L=4u W=2.91u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=1.048p as=1.048p pd=3.63u ps=3.63u}
C {symbols/pfet_03v3.sym} 600 0 0 0 {name=PC spiceprefix=X model=pfet_03v3 m=1 L=0.5u W=1.3u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0.468p as=0.468p pd=2.02u ps=2.02u}
C {symbols/nfet_03v3.sym} 760 320 0 0 {name=CI1 spiceprefix=X model=nfet_03v3 m=4 L=0.28u W=0.5u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0.18p as=0.18p pd=1.22u ps=1.22u}
C {symbols/nfet_03v3.sym} 920 320 0 0 {name=CI2 spiceprefix=X model=nfet_03v3 m=4 L=0.28u W=0.5u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0.18p as=0.18p pd=1.22u ps=1.22u}
C {symbols/nfet_03v3.sym} 1080 320 0 0 {name=CI3 spiceprefix=X model=nfet_03v3 m=4 L=0.28u W=0.5u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0.18p as=0.18p pd=1.22u ps=1.22u}
C {symbols/nfet_03v3.sym} 1240 320 0 0 {name=CI4 spiceprefix=X model=nfet_03v3 m=4 L=0.28u W=0.5u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0.18p as=0.18p pd=1.22u ps=1.22u}
C {symbols/pfet_03v3.sym} 760 440 0 0 {name=CJ1 spiceprefix=X model=pfet_03v3 m=4 L=0.28u W=1u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0.36p as=0.36p pd=1.72u ps=1.72u}
C {symbols/pfet_03v3.sym} 920 440 0 0 {name=CJ2 spiceprefix=X model=pfet_03v3 m=4 L=0.28u W=1u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0.36p as=0.36p pd=1.72u ps=1.72u}
C {symbols/pfet_03v3.sym} 1080 440 0 0 {name=CJ3 spiceprefix=X model=pfet_03v3 m=4 L=0.28u W=1u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0.36p as=0.36p pd=1.72u ps=1.72u}
C {symbols/pfet_03v3.sym} 1240 440 0 0 {name=CJ4 spiceprefix=X model=pfet_03v3 m=4 L=0.28u W=1u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0.36p as=0.36p pd=1.72u ps=1.72u}
C {symbols/nfet_03v3.sym} 1500 550 0 0 {name=CF1 spiceprefix=X model=nfet_03v3 m=4 L=0.28u W=4u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=1.44p as=1.44p pd=4.72u ps=4.72u}
C {symbols/nfet_03v3.sym} 2220 550 0 0 {name=CF2 spiceprefix=X model=nfet_03v3 m=4 L=0.28u W=4u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=1.44p as=1.44p pd=4.72u ps=4.72u}
C {symbols/nfet_03v3.sym} 1980 550 0 0 {name=CF3 spiceprefix=X model=nfet_03v3 m=4 L=0.28u W=4u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=1.44p as=1.44p pd=4.72u ps=4.72u}
C {symbols/nfet_03v3.sym} 1740 550 0 0 {name=CF4 spiceprefix=X model=nfet_03v3 m=4 L=0.28u W=4u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=1.44p as=1.44p pd=4.72u ps=4.72u}
C {symbols/pfet_03v3.sym} 1500 130 0 0 {name=CT1 spiceprefix=X model=pfet_03v3 m=4 L=0.28u W=10u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=3.6p as=3.6p pd=10.72u ps=10.72u}
C {symbols/pfet_03v3.sym} 2220 130 0 0 {name=CT2 spiceprefix=X model=pfet_03v3 m=4 L=0.28u W=10u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=3.6p as=3.6p pd=10.72u ps=10.72u}
C {symbols/pfet_03v3.sym} 1980 130 0 0 {name=CT3 spiceprefix=X model=pfet_03v3 m=4 L=0.28u W=10u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=3.6p as=3.6p pd=10.72u ps=10.72u}
C {symbols/pfet_03v3.sym} 1740 130 0 0 {name=CT4 spiceprefix=X model=pfet_03v3 m=4 L=0.28u W=10u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=3.6p as=3.6p pd=10.72u ps=10.72u}
C {lab_pin.sym} 20 40 0 0 {name=p13 lab=ibias}
C {lab_pin.sym} -20 0 0 0 {name=p14 lab=ibias}
C {vdd_tap.sym} 20 -30 0 0 {name=p15 lab=vdd}
C {lab_pin.sym} 770 100 0 0 {name=p16 lab=tail}
C {lab_pin.sym} 860 0 0 0 {name=p17 lab=ibias}
C {vdd_tap.sym} 900 -30 0 0 {name=p18 lab=vdd}
C {lab_pin.sym} 770 180 0 0 {name=p19 lab=f1}
C {lab_pin.sym} 730 140 0 0 {name=p20 lab=gp}
C {lab_pin.sym} 990 180 0 0 {name=p21 lab=f2}
C {lab_pin.sym} 1030 140 0 1 {name=p22 lab=gn}
C {lab_pin.sym} 1640 640 0 0 {name=p23 lab=f1}
C {lab_pin.sym} 1600 680 0 0 {name=p24 lab=vbn}
C {vss_tap.sym} 1640 710 0 0 {name=p25 lab=vss}
C {lab_pin.sym} 2120 640 0 0 {name=p26 lab=f2}
C {lab_pin.sym} 2080 680 0 0 {name=p27 lab=vbn}
C {vss_tap.sym} 2120 710 0 0 {name=p28 lab=vss}
C {lab_pin.sym} 1650 390 0 1 {name=p29 lab=outn}
C {lab_pin.sym} 1600 420 0 0 {name=p30 lab=vcn}
C {lab_pin.sym} 1530 520 0 1 {name=p31 lab=e1}
C {bulk.sym} 1640 420 0 0 {name=p32 lab=vss}
C {lab_pin.sym} 2130 390 0 1 {name=p33 lab=outp}
C {lab_pin.sym} 2080 420 0 0 {name=p34 lab=vcn}
C {lab_pin.sym} 2010 520 0 1 {name=p35 lab=e2}
C {bulk.sym} 2120 420 0 0 {name=p36 lab=vss}
C {lab_pin.sym} 1530 100 0 1 {name=p37 lab=c1}
C {lab_pin.sym} 1480 0 0 0 {name=p38 lab=ibias}
C {vdd_tap.sym} 1520 -30 0 0 {name=p39 lab=vdd}
C {lab_pin.sym} 1720 0 0 0 {name=p40 lab=cmfb_ctl}
C {vdd_tap.sym} 1760 -30 0 0 {name=p41 lab=vdd}
C {lab_pin.sym} 2000 40 0 0 {name=p42 lab=c2}
C {lab_pin.sym} 1960 0 0 0 {name=p43 lab=ibias}
C {vdd_tap.sym} 2000 -30 0 0 {name=p44 lab=vdd}
C {lab_pin.sym} 2200 0 0 0 {name=p45 lab=cmfb_ctl}
C {vdd_tap.sym} 2240 -30 0 0 {name=p46 lab=vdd}
C {lab_pin.sym} 1600 260 0 0 {name=p47 lab=vcp}
C {lab_pin.sym} 1640 220 0 0 {name=p48 lab=h1}
C {bulk.sym} 1640 260 0 0 {name=p49 lab=vdd}
C {lab_pin.sym} 2080 260 0 0 {name=p50 lab=vcp}
C {lab_pin.sym} 2120 220 0 0 {name=p51 lab=h2}
C {bulk.sym} 2120 260 0 0 {name=p52 lab=vdd}
C {lab_pin.sym} 170 440 0 0 {name=p53 lab=vbn}
C {lab_pin.sym} 180 0 0 0 {name=p54 lab=ibias}
C {vdd_tap.sym} 220 -30 0 0 {name=p55 lab=vdd}
C {vss_tap.sym} 220 470 0 0 {name=p56 lab=vss}
C {lab_pin.sym} 370 440 0 0 {name=p57 lab=vcn}
C {lab_pin.sym} 380 0 0 0 {name=p58 lab=ibias}
C {vdd_tap.sym} 420 -30 0 0 {name=p59 lab=vdd}
C {vss_tap.sym} 420 470 0 0 {name=p60 lab=vss}
C {lab_pin.sym} 580 -10 0 0 {name=p61 lab=vcp}
C {vss_tap.sym} 620 470 0 0 {name=p62 lab=vss}
C {vdd_tap.sym} 620 -30 0 0 {name=p63 lab=vdd}
C {lab_pin.sym} 780 280 0 0 {name=p64 lab=gp}
C {lab_pin.sym} 740 320 0 0 {name=p65 lab=cha}
C {lab_pin.sym} 780 360 0 0 {name=p66 lab=inp}
C {bulk.sym} 780 320 0 0 {name=p67 lab=vss}
C {lab_pin.sym} 940 280 0 0 {name=p68 lab=gn}
C {lab_pin.sym} 900 300 0 0 {name=p69 lab=cha}
C {lab_pin.sym} 940 360 0 0 {name=p70 lab=inn}
C {bulk.sym} 940 320 0 0 {name=p71 lab=vss}
C {lab_pin.sym} 1100 280 0 0 {name=p72 lab=gn}
C {lab_pin.sym} 1060 300 0 0 {name=p73 lab=chb}
C {lab_pin.sym} 1100 360 0 0 {name=p74 lab=inp}
C {bulk.sym} 1100 320 0 0 {name=p75 lab=vss}
C {lab_pin.sym} 1260 280 0 0 {name=p76 lab=gp}
C {lab_pin.sym} 1220 300 0 0 {name=p77 lab=chb}
C {lab_pin.sym} 1260 360 0 0 {name=p78 lab=inn}
C {bulk.sym} 1260 320 0 0 {name=p79 lab=vss}
C {lab_pin.sym} 780 480 0 0 {name=p80 lab=gp}
C {lab_pin.sym} 740 420 0 0 {name=p81 lab=chab}
C {lab_pin.sym} 780 400 0 0 {name=p82 lab=inp}
C {bulk.sym} 780 440 0 0 {name=p83 lab=vdd}
C {lab_pin.sym} 940 480 0 0 {name=p84 lab=gn}
C {lab_pin.sym} 900 420 0 0 {name=p85 lab=chab}
C {lab_pin.sym} 940 400 0 0 {name=p86 lab=inn}
C {bulk.sym} 940 440 0 0 {name=p87 lab=vdd}
C {lab_pin.sym} 1100 480 0 0 {name=p88 lab=gn}
C {lab_pin.sym} 1060 420 0 0 {name=p89 lab=chbb}
C {lab_pin.sym} 1100 400 0 0 {name=p90 lab=inp}
C {bulk.sym} 1100 440 0 0 {name=p91 lab=vdd}
C {lab_pin.sym} 1260 480 0 0 {name=p92 lab=gp}
C {lab_pin.sym} 1220 420 0 0 {name=p93 lab=chbb}
C {lab_pin.sym} 1260 400 0 0 {name=p94 lab=inn}
C {bulk.sym} 1260 440 0 0 {name=p95 lab=vdd}
C {lab_pin.sym} 1480 550 0 0 {name=p96 lab=cha}
C {lab_pin.sym} 1520 590 0 0 {name=p97 lab=f1}
C {bulk.sym} 1520 550 0 0 {name=p98 lab=vss}
C {lab_pin.sym} 2200 550 0 0 {name=p99 lab=cha}
C {lab_pin.sym} 2240 590 0 0 {name=p100 lab=f2}
C {bulk.sym} 2240 550 0 0 {name=p101 lab=vss}
C {lab_pin.sym} 1960 550 0 0 {name=p102 lab=chb}
C {lab_pin.sym} 2000 590 0 0 {name=p103 lab=f1}
C {bulk.sym} 2000 550 0 0 {name=p104 lab=vss}
C {lab_pin.sym} 1720 550 0 0 {name=p105 lab=chb}
C {lab_pin.sym} 1760 590 0 0 {name=p106 lab=f2}
C {bulk.sym} 1760 550 0 0 {name=p107 lab=vss}
C {lab_pin.sym} 1480 130 0 0 {name=p108 lab=chab}
C {bulk.sym} 1520 130 0 0 {name=p109 lab=vdd}
C {lab_pin.sym} 2200 130 0 0 {name=p110 lab=chab}
C {bulk.sym} 2240 130 0 0 {name=p111 lab=vdd}
C {lab_pin.sym} 1960 130 0 0 {name=p112 lab=chbb}
C {lab_pin.sym} 2000 90 0 0 {name=p113 lab=c1}
C {bulk.sym} 2000 130 0 0 {name=p114 lab=vdd}
C {lab_pin.sym} 1720 130 0 0 {name=p115 lab=chbb}
C {lab_pin.sym} 1760 90 0 0 {name=p116 lab=c2}
C {bulk.sym} 1760 130 0 0 {name=p117 lab=vdd}
