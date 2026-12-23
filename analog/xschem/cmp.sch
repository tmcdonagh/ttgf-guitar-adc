v {xschem version=3.4.5 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
T {cmp: comparator} -258 -224 0 0 0.5 0.5 {}
T {StrongARM: reset to vdd while clk is low} -120 490 0 0 0.3 0.3 {layer=8}
T {inverters} 1080 330 0 0 0.3 0.3 {layer=8}
T {NOR latch: q, qb hold during reset} 1480 360 0 0 0.3 0.3 {layer=8}
N 390 410 390 440 {lab=vss}
N 280 -30 280 0 {lab=vdd}
N 500 -30 500 0 {lab=vdd}
N 80 -30 80 0 {lab=vdd}
N 700 -30 700 0 {lab=vdd}
N -100 -30 -100 0 {lab=vdd}
N 880 -30 880 0 {lab=vdd}
N 1140 220 1140 250 {lab=vss}
N 1140 30 1140 60 {lab=vdd}
N 1320 220 1320 250 {lab=vss}
N 1320 30 1320 60 {lab=vdd}
N 1500 260 1500 290 {lab=vss}
N 1680 260 1680 290 {lab=vss}
N 1560 -30 1560 0 {lab=vdd}
N 1880 260 1880 290 {lab=vss}
N 2060 260 2060 290 {lab=vss}
N 1940 -30 1940 0 {lab=vdd}
N 1560 30 1560 70 {lab=xQ}
N 1940 30 1940 70 {lab=xB}
N 280 190 280 260 {lab=dp}
N 500 190 500 260 {lab=dn}
N 280 30 280 130 {lab=op}
N 500 30 500 130 {lab=on}
N 1140 90 1140 190 {lab=s}
N 1320 90 1320 190 {lab=r}
N 240 0 240 160 {lab=on}
N 540 0 540 160 {lab=op}
N 1100 60 1100 220 {lab=op}
N 1280 60 1280 220 {lab=on}
N 40 0 40 40 {lab=clk}
N -140 40 40 40 {lab=clk}
N -140 0 -140 40 {lab=clk}
N 740 0 740 40 {lab=clk}
N 740 40 920 40 {lab=clk}
N 920 0 920 40 {lab=clk}
N 1500 230 1680 230 {lab=q}
N 1880 230 2060 230 {lab=qb}
N 80 30 280 30 {lab=op}
N 500 30 700 30 {lab=on}
N 1500 230 1560 230 {lab=q}
N 1560 130 1560 230 {lab=q}
N 1880 230 1940 230 {lab=qb}
N 1940 130 1940 230 {lab=qb}
N 280 380 390 380 {lab=t}
N 280 320 280 380 {lab=t}
N 390 380 500 380 {lab=t}
N 500 320 500 380 {lab=t}
N 390 370 390 380 {lab=t}
N 280 260 290 260 {lab=dp}
N 490 260 500 260 {lab=dn}
N 80 30 80 40 {lab=op}
N 240 -10 240 0 {lab=on}
N 490 130 500 130 {lab=on}
N 540 -10 540 0 {lab=op}
N -140 -10 -140 0 {lab=clk}
N 740 -10 740 0 {lab=clk}
N -100 30 -100 50 {lab=dp}
N 880 30 880 50 {lab=dn}
N 1140 190 1150 190 {lab=s}
N 1100 50 1100 60 {lab=op}
N 1320 190 1330 190 {lab=r}
N 1280 50 1280 60 {lab=on}
N 1500 220 1500 230 {lab=q}
N 1560 70 1570 70 {lab=xQ}
N 1880 220 1880 230 {lab=qb}
N 1940 70 1950 70 {lab=xB}
C {iopin.sym} -260 -50 0 1 {name=p1 lab=vdd}
C {iopin.sym} -260 -20 0 1 {name=p2 lab=vss}
C {ipin.sym} -260 10 0 0 {name=p3 lab=inp}
C {ipin.sym} -260 40 0 0 {name=p4 lab=inn}
C {ipin.sym} -260 70 0 0 {name=p5 lab=clk}
C {opin.sym} 2220 -50 0 0 {name=p6 lab=q}
C {opin.sym} 2220 -20 0 0 {name=p7 lab=qb}
C {symbols/nfet_03v3.sym} 370 410 0 0 {name=MT spiceprefix=X model=nfet_03v3 m=1 L=0.28u W=8.0u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0 as=0 pd=0 ps=0}
C {symbols/nfet_03v3.sym} 260 290 0 0 {name=M1 spiceprefix=X model=nfet_03v3 m=1 L=0.5u W=6.0u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0 as=0 pd=0 ps=0}
C {symbols/nfet_03v3.sym} 520 290 0 1 {name=M2 spiceprefix=X model=nfet_03v3 m=1 L=0.5u W=6.0u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0 as=0 pd=0 ps=0}
C {symbols/nfet_03v3.sym} 260 160 0 0 {name=M3 spiceprefix=X model=nfet_03v3 m=1 L=0.28u W=2.0u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0 as=0 pd=0 ps=0}
C {symbols/nfet_03v3.sym} 520 160 0 1 {name=M4 spiceprefix=X model=nfet_03v3 m=1 L=0.28u W=2.0u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0 as=0 pd=0 ps=0}
C {symbols/pfet_03v3.sym} 260 0 0 0 {name=M5 spiceprefix=X model=pfet_03v3 m=1 L=0.28u W=4.0u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0 as=0 pd=0 ps=0}
C {symbols/pfet_03v3.sym} 520 0 0 1 {name=M6 spiceprefix=X model=pfet_03v3 m=1 L=0.28u W=4.0u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0 as=0 pd=0 ps=0}
C {symbols/pfet_03v3.sym} 60 0 0 0 {name=MR0 spiceprefix=X model=pfet_03v3 m=1 L=0.28u W=1.0u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0 as=0 pd=0 ps=0}
C {symbols/pfet_03v3.sym} 720 0 0 1 {name=MR1 spiceprefix=X model=pfet_03v3 m=1 L=0.28u W=1.0u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0 as=0 pd=0 ps=0}
C {symbols/pfet_03v3.sym} -120 0 0 0 {name=MR2 spiceprefix=X model=pfet_03v3 m=1 L=0.28u W=1.0u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0 as=0 pd=0 ps=0}
C {symbols/pfet_03v3.sym} 900 0 0 1 {name=MR3 spiceprefix=X model=pfet_03v3 m=1 L=0.28u W=1.0u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0 as=0 pd=0 ps=0}
C {symbols/nfet_03v3.sym} 1120 220 0 0 {name=MISn spiceprefix=X model=nfet_03v3 m=1 L=0.28u W=1.0u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0 as=0 pd=0 ps=0}
C {symbols/pfet_03v3.sym} 1120 60 0 0 {name=MISp spiceprefix=X model=pfet_03v3 m=1 L=0.28u W=2.0u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0 as=0 pd=0 ps=0}
C {symbols/nfet_03v3.sym} 1300 220 0 0 {name=MIRn spiceprefix=X model=nfet_03v3 m=1 L=0.28u W=1.0u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0 as=0 pd=0 ps=0}
C {symbols/pfet_03v3.sym} 1300 60 0 0 {name=MIRp spiceprefix=X model=pfet_03v3 m=1 L=0.28u W=2.0u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0 as=0 pd=0 ps=0}
C {symbols/nfet_03v3.sym} 1480 260 0 0 {name=MNQa spiceprefix=X model=nfet_03v3 m=1 L=0.28u W=1.0u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0 as=0 pd=0 ps=0}
C {symbols/nfet_03v3.sym} 1660 260 0 0 {name=MNQb spiceprefix=X model=nfet_03v3 m=1 L=0.28u W=1.0u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0 as=0 pd=0 ps=0}
C {symbols/pfet_03v3.sym} 1540 0 0 0 {name=MNQp1 spiceprefix=X model=pfet_03v3 m=1 L=0.28u W=4.0u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0 as=0 pd=0 ps=0}
C {symbols/pfet_03v3.sym} 1540 100 0 0 {name=MNQp2 spiceprefix=X model=pfet_03v3 m=1 L=0.28u W=4.0u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0 as=0 pd=0 ps=0}
C {symbols/nfet_03v3.sym} 1860 260 0 0 {name=MNBa spiceprefix=X model=nfet_03v3 m=1 L=0.28u W=1.0u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0 as=0 pd=0 ps=0}
C {symbols/nfet_03v3.sym} 2040 260 0 0 {name=MNBb spiceprefix=X model=nfet_03v3 m=1 L=0.28u W=1.0u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0 as=0 pd=0 ps=0}
C {symbols/pfet_03v3.sym} 1920 0 0 0 {name=MNBp1 spiceprefix=X model=pfet_03v3 m=1 L=0.28u W=4.0u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0 as=0 pd=0 ps=0}
C {symbols/pfet_03v3.sym} 1920 100 0 0 {name=MNBp2 spiceprefix=X model=pfet_03v3 m=1 L=0.28u W=4.0u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0 as=0 pd=0 ps=0}
C {lab_pin.sym} 390 370 0 0 {name=p8 lab=t}
C {lab_pin.sym} 350 410 0 0 {name=p9 lab=clk}
C {vss_tap.sym} 390 440 0 0 {name=p10 lab=vss}
C {lab_pin.sym} 290 260 0 1 {name=p11 lab=dp}
C {lab_pin.sym} 240 290 0 0 {name=p12 lab=inp}
C {bulk.sym} 280 290 0 0 {name=p13 lab=vss}
C {lab_pin.sym} 490 260 0 0 {name=p14 lab=dn}
C {lab_pin.sym} 540 290 0 1 {name=p15 lab=inn}
C {bulk.sym} 500 290 0 1 {name=p16 lab=vss}
C {lab_pin.sym} 80 40 0 0 {name=p17 lab=op}
C {lab_pin.sym} 240 -10 0 0 {name=p18 lab=on}
C {bulk.sym} 280 160 0 0 {name=p19 lab=vss}
C {lab_pin.sym} 490 130 0 0 {name=p20 lab=on}
C {lab_pin.sym} 540 -10 0 1 {name=p21 lab=op}
C {bulk.sym} 500 160 0 1 {name=p22 lab=vss}
C {vdd_tap.sym} 280 -30 0 0 {name=p23 lab=vdd}
C {vdd_tap.sym} 500 -30 0 0 {name=p24 lab=vdd}
C {lab_pin.sym} -140 -10 0 0 {name=p25 lab=clk}
C {vdd_tap.sym} 80 -30 0 0 {name=p26 lab=vdd}
C {lab_pin.sym} 740 -10 0 1 {name=p27 lab=clk}
C {vdd_tap.sym} 700 -30 0 0 {name=p28 lab=vdd}
C {lab_pin.sym} -100 50 0 0 {name=p29 lab=dp}
C {vdd_tap.sym} -100 -30 0 0 {name=p30 lab=vdd}
C {lab_pin.sym} 880 50 0 0 {name=p31 lab=dn}
C {vdd_tap.sym} 880 -30 0 0 {name=p32 lab=vdd}
C {lab_pin.sym} 1150 190 0 1 {name=p33 lab=s}
C {lab_pin.sym} 1100 50 0 0 {name=p34 lab=op}
C {vss_tap.sym} 1140 250 0 0 {name=p35 lab=vss}
C {vdd_tap.sym} 1140 30 0 0 {name=p36 lab=vdd}
C {lab_pin.sym} 1330 190 0 1 {name=p37 lab=r}
C {lab_pin.sym} 1280 50 0 0 {name=p38 lab=on}
C {vss_tap.sym} 1320 250 0 0 {name=p39 lab=vss}
C {vdd_tap.sym} 1320 30 0 0 {name=p40 lab=vdd}
C {lab_pin.sym} 1500 220 0 0 {name=p41 lab=q}
C {lab_pin.sym} 1460 260 0 0 {name=p42 lab=r}
C {vss_tap.sym} 1500 290 0 0 {name=p43 lab=vss}
C {lab_pin.sym} 1640 260 0 0 {name=p44 lab=qb}
C {vss_tap.sym} 1680 290 0 0 {name=p45 lab=vss}
C {lab_pin.sym} 1570 70 0 1 {name=p46 lab=xQ}
C {lab_pin.sym} 1520 0 0 0 {name=p47 lab=r}
C {vdd_tap.sym} 1560 -30 0 0 {name=p48 lab=vdd}
C {lab_pin.sym} 1520 100 0 0 {name=p49 lab=qb}
C {bulk.sym} 1560 100 0 0 {name=p50 lab=vdd}
C {lab_pin.sym} 1880 220 0 0 {name=p51 lab=qb}
C {lab_pin.sym} 1840 260 0 0 {name=p52 lab=s}
C {vss_tap.sym} 1880 290 0 0 {name=p53 lab=vss}
C {lab_pin.sym} 2020 260 0 0 {name=p54 lab=q}
C {vss_tap.sym} 2060 290 0 0 {name=p55 lab=vss}
C {lab_pin.sym} 1950 70 0 1 {name=p56 lab=xB}
C {lab_pin.sym} 1900 0 0 0 {name=p57 lab=s}
C {vdd_tap.sym} 1940 -30 0 0 {name=p58 lab=vdd}
C {lab_pin.sym} 1900 100 0 0 {name=p59 lab=q}
C {bulk.sym} 1940 100 0 0 {name=p60 lab=vdd}
