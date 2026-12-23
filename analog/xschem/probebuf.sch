v {xschem version=3.4.5 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
T {probebuf: probe buffer} -208 -224 0 0 0.5 0.5 {}
T {enable} -20 400 0 0 0.3 0.3 {layer=8}
T {bias legs: vbn, vcn, vcp} 740 400 0 0 0.3 0.3 {layer=8}
T {input switch} -20 1080 0 0 0.3 0.3 {layer=8}
T {native input pair} 400 1080 0 0 0.3 0.3 {layer=8}
T {folded cascode} 980 1080 0 0 0.3 0.3 {layer=8}
T {output to ua[3]} 1620 1080 0 0 0.3 0.3 {layer=8}
N 20 -30 20 0 {lab=vdd}
N 20 300 20 330 {lab=vss}
N 160 950 160 980 {lab=vss}
N 420 -30 420 0 {lab=vdd}
N 840 590 840 620 {lab=vdd}
N 1440 590 1440 620 {lab=vdd}
N 960 300 960 330 {lab=vss}
N 600 -30 600 0 {lab=vdd}
N 800 -30 800 0 {lab=vdd}
N 800 300 800 330 {lab=vss}
N 1140 -30 1140 0 {lab=vdd}
N 1140 300 1140 330 {lab=vss}
N 1320 300 1320 330 {lab=vss}
N 1320 -30 1320 0 {lab=vdd}
N 520 980 520 1010 {lab=vss}
N 1020 590 1020 620 {lab=vdd}
N 1240 590 1240 620 {lab=vdd}
N 1020 980 1020 1010 {lab=vss}
N 1240 980 1240 1010 {lab=vss}
N 1680 590 1680 620 {lab=vdd}
N 1680 980 1680 1010 {lab=vss}
N 1020 650 1020 700 {lab=f1p}
N 1240 650 1240 700 {lab=f2p}
N 1020 900 1020 950 {lab=f1n}
N 1240 900 1240 950 {lab=f2n}
N 1020 760 1020 840 {lab=x1}
N 1240 760 1240 840 {lab=x2}
N 160 830 160 920 {lab=g}
N 560 30 600 30 {lab=pb}
N 560 0 560 30 {lab=pb}
N 760 270 800 270 {lab=vbn}
N 760 270 760 300 {lab=vbn}
N 1100 270 1140 270 {lab=vcn}
N 1100 270 1100 300 {lab=vcn}
N 1280 30 1320 30 {lab=vcp}
N 1280 0 1280 30 {lab=vcp}
N 120 800 120 950 {lab=enb}
N 800 270 960 270 {lab=vbn}
N 420 30 600 30 {lab=pb}
N 220 30 420 30 {lab=pb}
N 420 880 620 880 {lab=tn}
N 840 650 980 650 {lab=x1}
N 980 620 980 650 {lab=x1}
N 420 880 520 880 {lab=tn}
N 520 880 520 950 {lab=tn}
N 980 690 980 730 {lab=vcp}
N 980 690 1200 690 {lab=vcp}
N 1200 690 1200 730 {lab=vcp}
N 980 830 980 870 {lab=vcn}
N 980 830 1200 830 {lab=vcn}
N 1200 830 1200 870 {lab=vcn}
N 980 940 980 980 {lab=vbn}
N 980 940 1200 940 {lab=vbn}
N 1200 940 1200 980 {lab=vbn}
N 20 30 180 30 {lab=enb}
N 180 0 180 30 {lab=enb}
N 600 30 760 30 {lab=pb}
N 760 0 760 30 {lab=pb}
N -80 830 160 830 {lab=g}
N -80 770 160 770 {lab=in}
N 800 30 800 270 {lab=vbn}
N 1140 30 1140 270 {lab=vcn}
N 1320 30 1320 270 {lab=vcp}
N 1680 650 1680 950 {lab=out}
N 1540 650 1680 650 {lab=out}
N 1540 650 1540 770 {lab=out}
N 20 30 20 40 {lab=enb}
N 20 260 20 270 {lab=enb}
N -80 830 -80 840 {lab=g}
N -40 780 -40 800 {lab=en}
N -80 760 -80 770 {lab=in}
N 120 790 120 800 {lab=enb}
N 220 30 220 40 {lab=pb}
N 220 -40 220 -30 {lab=ibias}
N 840 650 840 660 {lab=x1}
N 1440 650 1440 660 {lab=x2}
N 750 300 760 300 {lab=vbn}
N 1090 300 1100 300 {lab=vcn}
N 1280 -10 1280 0 {lab=vcp}
N 420 810 420 820 {lab=f1p}
N 420 880 420 890 {lab=tn}
N 620 810 620 820 {lab=f2p}
N 1020 700 1030 700 {lab=f1p}
N 1240 700 1250 700 {lab=f2p}
N 1020 840 1030 840 {lab=x1}
N 970 730 980 730 {lab=vcp}
N 1240 840 1250 840 {lab=x2}
N 970 870 980 870 {lab=vcn}
N 1020 950 1030 950 {lab=f1n}
N 1240 950 1250 950 {lab=f2n}
N 970 980 980 980 {lab=vbn}
N 1680 950 1690 950 {lab=out}
N 1540 830 1540 840 {lab=f2n}
C {iopin.sym} -210 -50 0 1 {name=p1 lab=vdd}
C {iopin.sym} -210 -20 0 1 {name=p2 lab=vss}
C {ipin.sym} -210 10 0 0 {name=p3 lab=in}
C {opin.sym} 1840 -50 0 0 {name=p4 lab=out}
C {ipin.sym} -210 40 0 0 {name=p5 lab=en}
C {ipin.sym} -210 70 0 0 {name=p6 lab=ibias}
C {symbols/pfet_03v3.sym} 0 0 0 0 {name=IEP spiceprefix=X model=pfet_03v3 m=1 L=0.28u W=2u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0.72p as=0.72p pd=2.72u ps=2.72u}
C {symbols/nfet_03v3.sym} 0 300 0 0 {name=IEN spiceprefix=X model=nfet_03v3 m=1 L=0.28u W=1u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0.36p as=0.36p pd=1.72u ps=1.72u}
C {symbols/nfet_03v3.sym} -60 800 2 0 {name=TN spiceprefix=X model=nfet_03v3 m=1 L=0.28u W=0.5u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0.18p as=0.18p pd=1.22u ps=1.22u}
C {symbols/pfet_03v3.sym} 140 800 0 0 {name=TP spiceprefix=X model=pfet_03v3 m=1 L=0.28u W=1u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0.36p as=0.36p pd=1.72u ps=1.72u}
C {symbols/nfet_03v3.sym} 140 950 0 0 {name=GD spiceprefix=X model=nfet_03v3 m=1 L=0.28u W=0.5u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0.18p as=0.18p pd=1.22u ps=1.22u}
C {symbols/pfet_03v3.sym} 200 0 0 0 {name=SB spiceprefix=X model=pfet_03v3 m=1 L=0.28u W=20u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=7.2p as=7.2p pd=20.72u ps=20.72u}
C {symbols/pfet_03v3.sym} 400 0 0 0 {name=SU spiceprefix=X model=pfet_03v3 m=1 L=0.28u W=2u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0.72p as=0.72p pd=2.72u ps=2.72u}
C {symbols/pfet_03v3.sym} 820 620 0 0 {name=SX1 spiceprefix=X model=pfet_03v3 m=1 L=0.28u W=2u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0.72p as=0.72p pd=2.72u ps=2.72u}
C {symbols/pfet_03v3.sym} 1420 620 0 0 {name=SX2 spiceprefix=X model=pfet_03v3 m=1 L=0.28u W=2u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0.72p as=0.72p pd=2.72u ps=2.72u}
C {symbols/nfet_03v3.sym} 940 300 0 0 {name=SN spiceprefix=X model=nfet_03v3 m=1 L=0.28u W=2u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0.72p as=0.72p pd=2.72u ps=2.72u}
C {symbols/pfet_03v3.sym} 580 0 0 0 {name=PD spiceprefix=X model=pfet_03v3 m=30 L=0.5u W=4.84u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=1.742p as=1.742p pd=5.56u ps=5.56u}
C {symbols/pfet_03v3.sym} 780 0 0 0 {name=PL1 spiceprefix=X model=pfet_03v3 m=1 L=0.5u W=4.84u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=1.742p as=1.742p pd=5.56u ps=5.56u}
C {symbols/nfet_03v3.sym} 780 300 0 0 {name=NB spiceprefix=X model=nfet_03v3 m=1 L=1u W=2.66u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0.9576p as=0.9576p pd=3.38u ps=3.38u}
C {symbols/pfet_03v3.sym} 1120 0 0 0 {name=PL2 spiceprefix=X model=pfet_03v3 m=1 L=0.5u W=4.84u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=1.742p as=1.742p pd=5.56u ps=5.56u}
C {symbols/nfet_03v3.sym} 1120 300 0 0 {name=NVC spiceprefix=X model=nfet_03v3 m=1 L=1.5u W=0.6u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0.216p as=0.216p pd=1.32u ps=1.32u}
C {symbols/nfet_03v3.sym} 1300 300 0 0 {name=NL3 spiceprefix=X model=nfet_03v3 m=1 L=1u W=2.66u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0.9576p as=0.9576p pd=3.38u ps=3.38u}
C {symbols/pfet_03v3.sym} 1300 0 0 0 {name=PVC spiceprefix=X model=pfet_03v3 m=1 L=0.5u W=1.5u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0.54p as=0.54p pd=2.22u ps=2.22u}
C {symbols/nfet_06v0_nvt.sym} 400 850 0 0 {name=N1 spiceprefix=X model=nfet_06v0_nvt m=1 L=8u W=1u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0.36p as=0.36p pd=1.72u ps=1.72u}
C {symbols/nfet_06v0_nvt.sym} 640 850 0 1 {name=N2 spiceprefix=X model=nfet_06v0_nvt m=1 L=8u W=1u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0.36p as=0.36p pd=1.72u ps=1.72u}
C {symbols/nfet_03v3.sym} 500 980 0 0 {name=NT spiceprefix=X model=nfet_03v3 m=1 L=1u W=1.06u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0.3816p as=0.3816p pd=1.78u ps=1.78u}
C {symbols/pfet_03v3.sym} 1000 620 0 0 {name=PF1 spiceprefix=X model=pfet_03v3 m=1 L=0.5u W=4.84u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=1.742p as=1.742p pd=5.56u ps=5.56u}
C {symbols/pfet_03v3.sym} 1220 620 0 0 {name=PF2 spiceprefix=X model=pfet_03v3 m=1 L=0.5u W=4.84u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=1.742p as=1.742p pd=5.56u ps=5.56u}
C {symbols/pfet_03v3.sym} 1000 730 0 0 {name=PC1 spiceprefix=X model=pfet_03v3 m=1 L=0.5u W=10u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=3.6p as=3.6p pd=10.72u ps=10.72u}
C {symbols/pfet_03v3.sym} 1220 730 0 0 {name=PC2 spiceprefix=X model=pfet_03v3 m=1 L=0.5u W=10u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=3.6p as=3.6p pd=10.72u ps=10.72u}
C {symbols/nfet_03v3.sym} 1000 870 0 0 {name=NC1 spiceprefix=X model=nfet_03v3 m=1 L=0.5u W=3u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=1.08p as=1.08p pd=3.72u ps=3.72u}
C {symbols/nfet_03v3.sym} 1220 870 0 0 {name=NC2 spiceprefix=X model=nfet_03v3 m=1 L=0.5u W=3u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=1.08p as=1.08p pd=3.72u ps=3.72u}
C {symbols/nfet_03v3.sym} 1000 980 0 0 {name=NS1 spiceprefix=X model=nfet_03v3 m=1 L=1u W=2.66u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0.9576p as=0.9576p pd=3.38u ps=3.38u}
C {symbols/nfet_03v3.sym} 1220 980 0 0 {name=NS2 spiceprefix=X model=nfet_03v3 m=1 L=1u W=2.66u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0.9576p as=0.9576p pd=3.38u ps=3.38u}
C {symbols/pfet_03v3.sym} 1660 620 0 0 {name=PO spiceprefix=X model=pfet_03v3 m=1 L=0.5u W=100u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=36p as=36p pd=100.7u ps=100.7u}
C {symbols/nfet_03v3.sym} 1660 980 0 0 {name=NO spiceprefix=X model=nfet_03v3 m=3 L=1u W=2.66u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0.9576p as=0.9576p pd=3.38u ps=3.38u}
C {capa.sym} 1540 800 0 0 {name=CC m=1 value=500.0f}
C {lab_pin.sym} 20 40 0 0 {name=p7 lab=enb}
C {lab_pin.sym} -20 0 0 0 {name=p8 lab=en}
C {vdd_tap.sym} 20 -30 0 0 {name=p9 lab=vdd}
C {lab_pin.sym} 20 260 0 0 {name=p10 lab=enb}
C {lab_pin.sym} -20 300 0 0 {name=p11 lab=en}
C {vss_tap.sym} 20 330 0 0 {name=p12 lab=vss}
C {lab_pin.sym} -80 840 0 0 {name=p13 lab=g}
C {lab_pin.sym} -40 780 0 1 {name=p14 lab=en}
C {lab_pin.sym} -80 760 0 0 {name=p15 lab=in}
C {bulk.sym} -80 800 0 1 {name=p16 lab=vss}
C {lab_pin.sym} 120 790 0 0 {name=p17 lab=enb}
C {bulk.sym} 160 800 0 0 {name=p18 lab=vdd}
C {vss_tap.sym} 160 980 0 0 {name=p19 lab=vss}
C {lab_pin.sym} 220 40 0 0 {name=p20 lab=pb}
C {lab_pin.sym} 220 -40 0 0 {name=p21 lab=ibias}
C {bulk.sym} 220 0 0 0 {name=p22 lab=vdd}
C {lab_pin.sym} 380 0 0 0 {name=p23 lab=en}
C {vdd_tap.sym} 420 -30 0 0 {name=p24 lab=vdd}
C {lab_pin.sym} 840 660 0 0 {name=p25 lab=x1}
C {lab_pin.sym} 800 620 0 0 {name=p26 lab=en}
C {vdd_tap.sym} 840 590 0 0 {name=p27 lab=vdd}
C {lab_pin.sym} 1440 660 0 0 {name=p28 lab=x2}
C {lab_pin.sym} 1400 620 0 0 {name=p29 lab=en}
C {vdd_tap.sym} 1440 590 0 0 {name=p30 lab=vdd}
C {lab_pin.sym} 750 300 0 0 {name=p31 lab=vbn}
C {lab_pin.sym} 920 300 0 0 {name=p32 lab=enb}
C {vss_tap.sym} 960 330 0 0 {name=p33 lab=vss}
C {vdd_tap.sym} 600 -30 0 0 {name=p34 lab=vdd}
C {vdd_tap.sym} 800 -30 0 0 {name=p35 lab=vdd}
C {vss_tap.sym} 800 330 0 0 {name=p36 lab=vss}
C {lab_pin.sym} 1090 300 0 0 {name=p37 lab=vcn}
C {lab_pin.sym} 1100 0 0 0 {name=p38 lab=pb}
C {vdd_tap.sym} 1140 -30 0 0 {name=p39 lab=vdd}
C {vss_tap.sym} 1140 330 0 0 {name=p40 lab=vss}
C {lab_pin.sym} 1280 -10 0 0 {name=p41 lab=vcp}
C {lab_pin.sym} 1280 300 0 0 {name=p42 lab=vbn}
C {vss_tap.sym} 1320 330 0 0 {name=p43 lab=vss}
C {vdd_tap.sym} 1320 -30 0 0 {name=p44 lab=vdd}
C {lab_pin.sym} 420 810 0 0 {name=p45 lab=f1p}
C {lab_pin.sym} 380 850 0 0 {name=p46 lab=out}
C {lab_pin.sym} 420 890 0 0 {name=p47 lab=tn}
C {bulk.sym} 420 850 0 0 {name=p48 lab=vss}
C {lab_pin.sym} 620 810 0 0 {name=p49 lab=f2p}
C {lab_pin.sym} 660 850 0 1 {name=p50 lab=g}
C {bulk.sym} 620 850 0 1 {name=p51 lab=vss}
C {lab_pin.sym} 480 980 0 0 {name=p52 lab=vbn}
C {vss_tap.sym} 520 1010 0 0 {name=p53 lab=vss}
C {lab_pin.sym} 1030 700 0 1 {name=p54 lab=f1p}
C {vdd_tap.sym} 1020 590 0 0 {name=p55 lab=vdd}
C {lab_pin.sym} 1250 700 0 1 {name=p56 lab=f2p}
C {lab_pin.sym} 1200 620 0 0 {name=p57 lab=x1}
C {vdd_tap.sym} 1240 590 0 0 {name=p58 lab=vdd}
C {lab_pin.sym} 1030 840 0 1 {name=p59 lab=x1}
C {lab_pin.sym} 970 730 0 0 {name=p60 lab=vcp}
C {bulk.sym} 1020 730 0 0 {name=p61 lab=vdd}
C {lab_pin.sym} 1250 840 0 1 {name=p62 lab=x2}
C {bulk.sym} 1240 730 0 0 {name=p63 lab=vdd}
C {lab_pin.sym} 970 870 0 0 {name=p64 lab=vcn}
C {lab_pin.sym} 1030 950 0 1 {name=p65 lab=f1n}
C {bulk.sym} 1020 870 0 0 {name=p66 lab=vss}
C {lab_pin.sym} 1250 950 0 1 {name=p67 lab=f2n}
C {bulk.sym} 1240 870 0 0 {name=p68 lab=vss}
C {lab_pin.sym} 970 980 0 0 {name=p69 lab=vbn}
C {vss_tap.sym} 1020 1010 0 0 {name=p70 lab=vss}
C {vss_tap.sym} 1240 1010 0 0 {name=p71 lab=vss}
C {lab_pin.sym} 1690 950 0 1 {name=p72 lab=out}
C {lab_pin.sym} 1640 620 0 0 {name=p73 lab=x2}
C {vdd_tap.sym} 1680 590 0 0 {name=p74 lab=vdd}
C {lab_pin.sym} 1640 980 0 0 {name=p75 lab=vbn}
C {vss_tap.sym} 1680 1010 0 0 {name=p76 lab=vss}
C {lab_pin.sym} 1540 840 0 0 {name=p77 lab=f2n}
