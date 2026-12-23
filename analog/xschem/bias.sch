v {xschem version=3.4.5 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
T {bias: bias generator} -378 -224 0 0 0.5 0.5 {}
T {startup} -280 560 0 0 0.3 0.3 {layer=8}
T {beta multiplier} 160 560 0 0 0.3 0.3 {layer=8}
T {10 uA reference} 600 560 0 0 0.3 0.3 {layer=8}
T {sink outputs: 80, 20, 100, 300 uA} 820 560 0 0 0.3 0.3 {layer=8}
N 420 330 420 350 {lab=sr}
N 420 410 420 430 {lab=rm}
N 180 -30 180 0 {lab=vdd}
N 420 -30 420 0 {lab=vdd}
N 180 300 180 330 {lab=vss}
N -220 -30 -220 0 {lab=vdd}
N -220 300 -220 330 {lab=vss}
N -20 160 -20 190 {lab=vss}
N 660 -30 660 0 {lab=vdd}
N 620 300 620 330 {lab=vss}
N 860 300 860 330 {lab=vss}
N 1100 300 1100 330 {lab=vss}
N 1340 300 1340 330 {lab=vss}
N 1580 300 1580 330 {lab=vss}
N 380 30 420 30 {lab=pg}
N 380 0 380 30 {lab=pg}
N 180 270 220 270 {lab=n1}
N 220 270 220 300 {lab=n1}
N 620 270 660 270 {lab=nb}
N 660 270 660 300 {lab=nb}
N 220 0 380 0 {lab=pg}
N 220 300 380 300 {lab=n1}
N 660 300 820 300 {lab=nb}
N 180 30 180 270 {lab=n1}
N 420 30 420 270 {lab=pg}
N 380 0 380 40 {lab=pg}
N 380 40 620 40 {lab=pg}
N 620 0 620 40 {lab=pg}
N -220 30 -220 270 {lab=su}
N 820 260 820 300 {lab=nb}
N 820 260 1060 260 {lab=nb}
N 1060 260 1060 300 {lab=nb}
N 1060 260 1060 300 {lab=nb}
N 1060 260 1300 260 {lab=nb}
N 1300 260 1300 300 {lab=nb}
N 1300 260 1300 300 {lab=nb}
N 1300 260 1540 260 {lab=nb}
N 1540 260 1540 300 {lab=nb}
N 660 30 660 300 {lab=nb}
N -220 270 -60 270 {lab=su}
N -60 160 -60 270 {lab=su}
N 170 270 180 270 {lab=n1}
N 220 -10 220 0 {lab=pg}
N 400 350 420 350 {lab=sr}
N 400 410 420 410 {lab=rm}
N -60 150 -60 160 {lab=su}
N -20 120 -20 130 {lab=pg}
N 620 260 620 270 {lab=nb}
N 860 270 870 270 {lab=ibn_ota1}
N 1100 270 1110 270 {lab=ibn_ota2}
N 1340 270 1350 270 {lab=ibn_inbuf}
N 1580 260 1580 270 {lab=ibn_probebuf}
C {iopin.sym} -380 -50 0 1 {name=p1 lab=vdd}
C {iopin.sym} -380 -20 0 1 {name=p2 lab=vss}
C {opin.sym} 1740 -50 0 0 {name=p3 lab=ibn_ota1}
C {opin.sym} 1740 -20 0 0 {name=p4 lab=ibn_ota2}
C {opin.sym} 1740 10 0 0 {name=p5 lab=ibn_inbuf}
C {opin.sym} 1740 40 0 0 {name=p6 lab=ibn_probebuf}
C {symbols/pfet_03v3.sym} 200 0 0 1 {name=P1 spiceprefix=X model=pfet_03v3 m=1 L=4.0u W=16.0u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0 as=0 pd=0 ps=0}
C {symbols/pfet_03v3.sym} 400 0 0 0 {name=P2 spiceprefix=X model=pfet_03v3 m=1 L=4.0u W=16.0u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0 as=0 pd=0 ps=0}
C {symbols/nfet_03v3.sym} 200 300 0 1 {name=N1 spiceprefix=X model=nfet_03v3 m=1 L=2.0u W=20.0u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0 as=0 pd=0 ps=0}
C {symbols/nfet_03v3.sym} 400 300 0 0 {name=N2 spiceprefix=X model=nfet_03v3 m=4 L=2.0u W=20.0u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0 as=0 pd=0 ps=0}
C {symbols/ppolyf_u_1k.sym} 420 380 2 1 {name=R spiceprefix=X model=ppolyf_u_1k m=1 L=10.1u W=2.0u}
C {symbols/pplus_u.sym} 420 460 2 1 {name=RP spiceprefix=X model=pplus_u m=1 L=13.3u W=2.0u}
C {symbols/pfet_03v3.sym} -240 0 0 0 {name=S1 spiceprefix=X model=pfet_03v3 m=1 L=50.0u W=0.5u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0 as=0 pd=0 ps=0}
C {symbols/nfet_03v3.sym} -240 300 0 0 {name=S2 spiceprefix=X model=nfet_03v3 m=1 L=1.0u W=8.0u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0 as=0 pd=0 ps=0}
C {symbols/nfet_03v3.sym} -40 160 0 0 {name=S3 spiceprefix=X model=nfet_03v3 m=1 L=1.0u W=1.0u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0 as=0 pd=0 ps=0}
C {symbols/pfet_03v3.sym} 640 0 0 0 {name=P3 spiceprefix=X model=pfet_03v3 m=1 L=4.0u W=16.0u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0 as=0 pd=0 ps=0}
C {symbols/nfet_03v3.sym} 640 300 0 1 {name=N3 spiceprefix=X model=nfet_03v3 m=1 L=2.0u W=4.0u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0 as=0 pd=0 ps=0}
C {symbols/nfet_03v3.sym} 840 300 0 0 {name=O_ibn_ota1 spiceprefix=X model=nfet_03v3 m=8 L=2.0u W=4.0u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0 as=0 pd=0 ps=0}
C {symbols/nfet_03v3.sym} 1080 300 0 0 {name=O_ibn_ota2 spiceprefix=X model=nfet_03v3 m=2 L=2.0u W=4.0u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0 as=0 pd=0 ps=0}
C {symbols/nfet_03v3.sym} 1320 300 0 0 {name=O_ibn_inbuf spiceprefix=X model=nfet_03v3 m=10 L=2.0u W=4.0u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0 as=0 pd=0 ps=0}
C {symbols/nfet_03v3.sym} 1560 300 0 0 {name=O_ibn_probebuf spiceprefix=X model=nfet_03v3 m=30 L=2.0u W=4.0u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0 as=0 pd=0 ps=0}
C {lab_pin.sym} 170 270 0 0 {name=p7 lab=n1}
C {lab_pin.sym} 220 -10 0 1 {name=p8 lab=pg}
C {vdd_tap.sym} 180 -30 0 0 {name=p9 lab=vdd}
C {vdd_tap.sym} 420 -30 0 0 {name=p10 lab=vdd}
C {vss_tap.sym} 180 330 0 0 {name=p11 lab=vss}
C {lab_pin.sym} 400 350 0 0 {name=p12 lab=sr}
C {bulk.sym} 420 300 0 0 {name=p13 lab=vss}
C {lab_pin.sym} 400 410 0 0 {name=p14 lab=rm}
C {bulk.sym} 400 380 0 1 {name=p15 lab=vss}
C {vss_tap.sym} 420 490 0 0 {name=p16 lab=vss}
C {bulk.sym} 400 460 0 1 {name=p17 lab=vdd}
C {lab_pin.sym} -60 150 0 0 {name=p18 lab=su}
C {lab_pin.sym} -260 0 0 0 {name=p19 lab=vss}
C {vdd_tap.sym} -220 -30 0 0 {name=p20 lab=vdd}
C {lab_pin.sym} -260 300 0 0 {name=p21 lab=n1}
C {vss_tap.sym} -220 330 0 0 {name=p22 lab=vss}
C {lab_pin.sym} -20 120 0 0 {name=p23 lab=pg}
C {vss_tap.sym} -20 190 0 0 {name=p24 lab=vss}
C {lab_pin.sym} 620 260 0 0 {name=p25 lab=nb}
C {vdd_tap.sym} 660 -30 0 0 {name=p26 lab=vdd}
C {vss_tap.sym} 620 330 0 0 {name=p27 lab=vss}
C {lab_pin.sym} 870 270 0 1 {name=p28 lab=ibn_ota1}
C {vss_tap.sym} 860 330 0 0 {name=p29 lab=vss}
C {lab_pin.sym} 1110 270 0 1 {name=p30 lab=ibn_ota2}
C {vss_tap.sym} 1100 330 0 0 {name=p31 lab=vss}
C {lab_pin.sym} 1350 270 0 1 {name=p32 lab=ibn_inbuf}
C {vss_tap.sym} 1340 330 0 0 {name=p33 lab=vss}
C {lab_pin.sym} 1580 260 0 1 {name=p34 lab=ibn_probebuf}
C {vss_tap.sym} 1580 330 0 0 {name=p35 lab=vss}
