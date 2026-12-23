v {xschem version=3.4.5 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
T {ota_fc: OTA1: folded cascode} -138 -224 0 0 0.5 0.5 {}
T {bias input and legs: vbn, vcn, vcp} 0 520 0 0 0.3 0.3 {layer=8}
T {tail and input pair} 760 520 0 0 0.3 0.3 {layer=8}
T {folded cascode, outn} 1260 520 0 0 0.3 0.3 {layer=8}
T {folded cascode, outp} 1700 520 0 0 0.3 0.3 {layer=8}
N 20 -30 20 0 {lab=vdd}
N 900 -30 900 0 {lab=vdd}
N 770 110 770 140 {lab=tail}
N 990 110 990 140 {lab=tail}
N 1350 440 1350 470 {lab=vss}
N 1790 440 1790 470 {lab=vss}
N 1240 -30 1240 0 {lab=vdd}
N 1460 -30 1460 0 {lab=vdd}
N 1680 -30 1680 0 {lab=vdd}
N 1900 -30 1900 0 {lab=vdd}
N 220 -30 220 0 {lab=vdd}
N 220 440 220 470 {lab=vss}
N 420 -30 420 0 {lab=vdd}
N 420 440 420 470 {lab=vss}
N 620 440 620 470 {lab=vss}
N 620 -30 620 0 {lab=vdd}
N 1350 340 1350 410 {lab=f1}
N 1790 340 1790 410 {lab=f2}
N 180 410 220 410 {lab=vbn}
N 180 410 180 440 {lab=vbn}
N 380 410 420 410 {lab=vcn}
N 380 410 380 440 {lab=vcn}
N 580 30 620 30 {lab=vcp}
N 580 0 580 30 {lab=vcp}
N 1350 160 1350 280 {lab=outn}
N 1790 160 1790 280 {lab=outp}
N 900 30 990 30 {lab=tail}
N 990 30 990 110 {lab=tail}
N 770 110 990 110 {lab=tail}
N 1240 30 1460 30 {lab=c1}
N 1240 30 1350 30 {lab=c1}
N 1350 30 1350 100 {lab=c1}
N 1680 30 1900 30 {lab=c2}
N 1680 30 1790 30 {lab=c2}
N 1790 30 1790 100 {lab=c2}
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
N 1350 410 1360 410 {lab=f1}
N 1790 410 1800 410 {lab=f2}
N 1350 280 1360 280 {lab=outn}
N 1790 280 1800 280 {lab=outp}
N 1240 30 1240 40 {lab=c1}
N 1680 30 1680 40 {lab=c2}
N 170 440 180 440 {lab=vbn}
N 370 440 380 440 {lab=vcn}
N 580 -10 580 0 {lab=vcp}
C {iopin.sym} -140 -50 0 1 {name=p1 lab=vdd}
C {iopin.sym} -140 -20 0 1 {name=p2 lab=vss}
C {ipin.sym} -140 10 0 0 {name=p3 lab=inp}
C {ipin.sym} -140 40 0 0 {name=p4 lab=inn}
C {opin.sym} 2060 -50 0 0 {name=p5 lab=outp}
C {opin.sym} 2060 -20 0 0 {name=p6 lab=outn}
C {ipin.sym} -140 70 0 0 {name=p7 lab=cmfb_ctl}
C {ipin.sym} -140 100 0 0 {name=p8 lab=ibias}
C {symbols/pfet_03v3.sym} 0 0 0 0 {name=PD spiceprefix=X model=pfet_03v3 m=32 L=1u W=4.71u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=1.696p as=1.696p pd=5.43u ps=5.43u}
C {symbols/pfet_03v3.sym} 880 0 0 0 {name=PT spiceprefix=X model=pfet_03v3 m=48 L=1u W=4.71u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=1.696p as=1.696p pd=5.43u ps=5.43u}
C {symbols/pfet_03v3.sym} 750 140 0 0 {name=P1 spiceprefix=X model=pfet_03v3 m=4 L=0.5u W=14.12u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=5.085p as=5.085p pd=14.85u ps=14.85u}
C {symbols/pfet_03v3.sym} 1010 140 0 1 {name=P2 spiceprefix=X model=pfet_03v3 m=4 L=0.5u W=14.12u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=5.085p as=5.085p pd=14.85u ps=14.85u}
C {symbols/nfet_03v3.sym} 1330 440 0 0 {name=N1 spiceprefix=X model=nfet_03v3 m=52 L=4u W=2.91u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=1.048p as=1.048p pd=3.63u ps=3.63u}
C {symbols/nfet_03v3.sym} 1770 440 0 0 {name=N2 spiceprefix=X model=nfet_03v3 m=52 L=4u W=2.91u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=1.048p as=1.048p pd=3.63u ps=3.63u}
C {symbols/nfet_03v3.sym} 1330 310 0 0 {name=N3 spiceprefix=X model=nfet_03v3 m=4 L=0.5u W=12.5u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=4.5p as=4.5p pd=13.22u ps=13.22u}
C {symbols/nfet_03v3.sym} 1770 310 0 0 {name=N4 spiceprefix=X model=nfet_03v3 m=4 L=0.5u W=12.5u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=4.5p as=4.5p pd=13.22u ps=13.22u}
C {symbols/pfet_03v3.sym} 1220 0 0 0 {name=P5a spiceprefix=X model=pfet_03v3 m=16 L=1u W=4.993u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=1.797p as=1.797p pd=5.713u ps=5.713u}
C {symbols/pfet_03v3.sym} 1440 0 0 0 {name=P5b spiceprefix=X model=pfet_03v3 m=12 L=1u W=4.993u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=1.797p as=1.797p pd=5.713u ps=5.713u}
C {symbols/pfet_03v3.sym} 1660 0 0 0 {name=P6a spiceprefix=X model=pfet_03v3 m=16 L=1u W=4.993u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=1.797p as=1.797p pd=5.713u ps=5.713u}
C {symbols/pfet_03v3.sym} 1880 0 0 0 {name=P6b spiceprefix=X model=pfet_03v3 m=12 L=1u W=4.993u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=1.797p as=1.797p pd=5.713u ps=5.713u}
C {symbols/pfet_03v3.sym} 1330 130 0 0 {name=P7 spiceprefix=X model=pfet_03v3 m=4 L=0.5u W=22.5u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=8.1p as=8.1p pd=23.22u ps=23.22u}
C {symbols/pfet_03v3.sym} 1770 130 0 0 {name=P8 spiceprefix=X model=pfet_03v3 m=4 L=0.5u W=22.5u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=8.1p as=8.1p pd=23.22u ps=23.22u}
C {symbols/pfet_03v3.sym} 200 0 0 0 {name=PL1 spiceprefix=X model=pfet_03v3 m=4 L=1u W=4.71u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=1.696p as=1.696p pd=5.43u ps=5.43u}
C {symbols/nfet_03v3.sym} 200 440 0 0 {name=NB spiceprefix=X model=nfet_03v3 m=4 L=4u W=2.91u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=1.048p as=1.048p pd=3.63u ps=3.63u}
C {symbols/pfet_03v3.sym} 400 0 0 0 {name=PL2 spiceprefix=X model=pfet_03v3 m=4 L=1u W=4.71u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=1.696p as=1.696p pd=5.43u ps=5.43u}
C {symbols/nfet_03v3.sym} 400 440 0 0 {name=NC spiceprefix=X model=nfet_03v3 m=1 L=0.5u W=0.4u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0.144p as=0.144p pd=1.12u ps=1.12u}
C {symbols/nfet_03v3.sym} 600 440 0 0 {name=NL3 spiceprefix=X model=nfet_03v3 m=4 L=4u W=2.91u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=1.048p as=1.048p pd=3.63u ps=3.63u}
C {symbols/pfet_03v3.sym} 600 0 0 0 {name=PC spiceprefix=X model=pfet_03v3 m=1 L=0.5u W=1.3u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0.468p as=0.468p pd=2.02u ps=2.02u}
C {lab_pin.sym} 20 40 0 0 {name=p9 lab=ibias}
C {lab_pin.sym} -20 0 0 0 {name=p10 lab=ibias}
C {vdd_tap.sym} 20 -30 0 0 {name=p11 lab=vdd}
C {lab_pin.sym} 770 100 0 0 {name=p12 lab=tail}
C {lab_pin.sym} 860 0 0 0 {name=p13 lab=ibias}
C {vdd_tap.sym} 900 -30 0 0 {name=p14 lab=vdd}
C {lab_pin.sym} 770 180 0 0 {name=p15 lab=f1}
C {lab_pin.sym} 730 140 0 0 {name=p16 lab=inp}
C {lab_pin.sym} 990 180 0 0 {name=p17 lab=f2}
C {lab_pin.sym} 1030 140 0 1 {name=p18 lab=inn}
C {lab_pin.sym} 1360 410 0 1 {name=p19 lab=f1}
C {lab_pin.sym} 1310 440 0 0 {name=p20 lab=vbn}
C {vss_tap.sym} 1350 470 0 0 {name=p21 lab=vss}
C {lab_pin.sym} 1800 410 0 1 {name=p22 lab=f2}
C {lab_pin.sym} 1750 440 0 0 {name=p23 lab=vbn}
C {vss_tap.sym} 1790 470 0 0 {name=p24 lab=vss}
C {lab_pin.sym} 1360 280 0 1 {name=p25 lab=outn}
C {lab_pin.sym} 1310 310 0 0 {name=p26 lab=vcn}
C {bulk.sym} 1350 310 0 0 {name=p27 lab=vss}
C {lab_pin.sym} 1800 280 0 1 {name=p28 lab=outp}
C {lab_pin.sym} 1750 310 0 0 {name=p29 lab=vcn}
C {bulk.sym} 1790 310 0 0 {name=p30 lab=vss}
C {lab_pin.sym} 1240 40 0 0 {name=p31 lab=c1}
C {lab_pin.sym} 1200 0 0 0 {name=p32 lab=ibias}
C {vdd_tap.sym} 1240 -30 0 0 {name=p33 lab=vdd}
C {lab_pin.sym} 1420 0 0 0 {name=p34 lab=cmfb_ctl}
C {vdd_tap.sym} 1460 -30 0 0 {name=p35 lab=vdd}
C {lab_pin.sym} 1680 40 0 0 {name=p36 lab=c2}
C {lab_pin.sym} 1640 0 0 0 {name=p37 lab=ibias}
C {vdd_tap.sym} 1680 -30 0 0 {name=p38 lab=vdd}
C {lab_pin.sym} 1860 0 0 0 {name=p39 lab=cmfb_ctl}
C {vdd_tap.sym} 1900 -30 0 0 {name=p40 lab=vdd}
C {lab_pin.sym} 1310 130 0 0 {name=p41 lab=vcp}
C {bulk.sym} 1350 130 0 0 {name=p42 lab=vdd}
C {lab_pin.sym} 1750 130 0 0 {name=p43 lab=vcp}
C {bulk.sym} 1790 130 0 0 {name=p44 lab=vdd}
C {lab_pin.sym} 170 440 0 0 {name=p45 lab=vbn}
C {lab_pin.sym} 180 0 0 0 {name=p46 lab=ibias}
C {vdd_tap.sym} 220 -30 0 0 {name=p47 lab=vdd}
C {vss_tap.sym} 220 470 0 0 {name=p48 lab=vss}
C {lab_pin.sym} 370 440 0 0 {name=p49 lab=vcn}
C {lab_pin.sym} 380 0 0 0 {name=p50 lab=ibias}
C {vdd_tap.sym} 420 -30 0 0 {name=p51 lab=vdd}
C {vss_tap.sym} 420 470 0 0 {name=p52 lab=vss}
C {lab_pin.sym} 580 -10 0 0 {name=p53 lab=vcp}
C {vss_tap.sym} 620 470 0 0 {name=p54 lab=vss}
C {vdd_tap.sym} 620 -30 0 0 {name=p55 lab=vdd}
