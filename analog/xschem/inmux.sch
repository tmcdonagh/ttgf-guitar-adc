v {xschem version=3.4.5 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
T {inmux: input bypass mux} -138 -224 0 0 0.5 0.5 {}
T {sel = 0: buffer} 360 180 0 0 0.3 0.3 {layer=8}
T {sel = 1: direct input} 880 180 0 0 0.3 0.3 {layer=8}
N 20 -30 20 0 {lab=vdd}
N 20 160 20 190 {lab=vss}
N 20 30 20 130 {lab=selb}
N -20 0 -20 160 {lab=sel}
N 300 110 540 110 {lab=out}
N 300 50 540 50 {lab=buf}
N 820 110 1060 110 {lab=out}
N 820 50 1060 50 {lab=ext}
N 540 110 820 110 {lab=out}
N 20 130 30 130 {lab=selb}
N -20 -10 -20 0 {lab=sel}
N 300 110 300 120 {lab=out}
N 340 60 340 80 {lab=selb}
N 300 40 300 50 {lab=buf}
N 860 60 860 80 {lab=sel}
N 820 40 820 50 {lab=ext}
C {iopin.sym} -140 -50 0 1 {name=p1 lab=vdd}
C {iopin.sym} -140 -20 0 1 {name=p2 lab=vss}
C {ipin.sym} -140 10 0 0 {name=p3 lab=buf}
C {ipin.sym} -140 40 0 0 {name=p4 lab=ext}
C {ipin.sym} -140 70 0 0 {name=p5 lab=sel}
C {opin.sym} 1220 -50 0 0 {name=p6 lab=out}
C {symbols/pfet_03v3.sym} 0 0 0 0 {name=IP spiceprefix=X model=pfet_03v3 m=1 L=0.28u W=2u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0.72p as=0.72p pd=2.72u ps=2.72u}
C {symbols/nfet_03v3.sym} 0 160 0 0 {name=IN spiceprefix=X model=nfet_03v3 m=1 L=0.28u W=1u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0.36p as=0.36p pd=1.72u ps=1.72u}
C {symbols/nfet_03v3.sym} 320 80 2 0 {name=BN spiceprefix=X model=nfet_03v3 m=1 L=0.28u W=8u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=2.88p as=2.88p pd=8.72u ps=8.72u}
C {symbols/pfet_03v3.sym} 520 80 0 0 {name=BP spiceprefix=X model=pfet_03v3 m=1 L=0.28u W=16u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=5.76p as=5.76p pd=16.72u ps=16.72u}
C {symbols/nfet_03v3.sym} 840 80 2 0 {name=EN spiceprefix=X model=nfet_03v3 m=1 L=0.28u W=8u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=2.88p as=2.88p pd=8.72u ps=8.72u}
C {symbols/pfet_03v3.sym} 1040 80 0 0 {name=EP spiceprefix=X model=pfet_03v3 m=1 L=0.28u W=16u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=5.76p as=5.76p pd=16.72u ps=16.72u}
C {lab_pin.sym} 30 130 0 1 {name=p7 lab=selb}
C {lab_pin.sym} -20 -10 0 0 {name=p8 lab=sel}
C {vdd_tap.sym} 20 -30 0 0 {name=p9 lab=vdd}
C {vss_tap.sym} 20 190 0 0 {name=p10 lab=vss}
C {lab_pin.sym} 300 120 0 0 {name=p11 lab=out}
C {lab_pin.sym} 340 60 0 1 {name=p12 lab=selb}
C {lab_pin.sym} 300 40 0 0 {name=p13 lab=buf}
C {bulk.sym} 300 80 0 1 {name=p14 lab=vss}
C {lab_pin.sym} 500 80 0 0 {name=p15 lab=sel}
C {bulk.sym} 540 80 0 0 {name=p16 lab=vdd}
C {lab_pin.sym} 860 60 0 1 {name=p17 lab=sel}
C {lab_pin.sym} 820 40 0 0 {name=p18 lab=ext}
C {bulk.sym} 820 80 0 1 {name=p19 lab=vss}
C {lab_pin.sym} 1020 80 0 0 {name=p20 lab=selb}
C {bulk.sym} 1060 80 0 0 {name=p21 lab=vdd}
