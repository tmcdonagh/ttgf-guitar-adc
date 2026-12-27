v {xschem version=3.4.5 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
T {tg_s: transmission gate, half size (Sbv1)} -248 -198 0 0 0.5 0.5 {}
N -200 -30 -120 -30 {lab=a}
N 120 30 200 30 {lab=b}
N -120 -30 120 -30 {lab=a}
N -120 30 120 30 {lab=b}
N 80 -20 80 0 {lab=enb}
C {ipin.sym} -200 -30 0 0 {name=p1 lab=a}
C {opin.sym} 200 30 0 0 {name=p2 lab=b}
C {ipin.sym} -250 -30 0 0 {name=p3 lab=en}
C {ipin.sym} -250 0 0 0 {name=p4 lab=enb}
C {lab_pin.sym} -250 30 0 0 {name=p5 lab=vdd}
C {lab_pin.sym} -250 60 0 0 {name=p6 lab=vss}
C {symbols/nfet_03v3.sym} -100 0 0 1 {name=N spiceprefix=X model=nfet_03v3 m=1 L=0.28u W=2.0u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0 as=0 pd=0 ps=0}
C {symbols/pfet_03v3.sym} 100 0 2 1 {name=P spiceprefix=X model=pfet_03v3 m=1 L=0.28u W=4.0u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0 as=0 pd=0 ps=0}
C {lab_pin.sym} -80 0 0 1 {name=p7 lab=en}
C {bulk.sym} -120 0 0 1 {name=p8 lab=vss}
C {lab_pin.sym} 80 -20 0 0 {name=p9 lab=enb}
C {bulk.sym} 120 0 0 0 {name=p10 lab=vdd}
