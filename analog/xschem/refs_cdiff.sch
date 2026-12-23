v {xschem version=3.4.5 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
T {refs_cdiff: VREFP-VREFN decoupling} -138 -198 0 0 0.5 0.5 {}
T {gate p, drain = source = n} -60 80 0 0 0.3 0.3 {layer=8}
N 20 -40 20 -30 {lab=n}
N 20 30 20 40 {lab=n}
C {ipin.sym} -140 -30 0 0 {name=p1 lab=p}
C {ipin.sym} -140 0 0 0 {name=p2 lab=n}
C {iopin.sym} -140 30 0 1 {name=p3 lab=vss}
C {symbols/nfet_03v3.sym} 0 0 0 0 {name=C spiceprefix=X model=nfet_03v3 m=27 L=10.0u W=10.0u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0 as=0 pd=0 ps=0}
C {lab_pin.sym} 20 -40 0 0 {name=p4 lab=n}
C {lab_pin.sym} -20 0 0 0 {name=p5 lab=p}
C {lab_pin.sym} 20 40 0 0 {name=p6 lab=n}
C {bulk.sym} 20 0 0 0 {name=p7 lab=vss}
