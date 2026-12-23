v {xschem version=3.4.5 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
T {infilt: input filter} -138 -198 0 0 0.5 0.5 {}
T {20 kohm, 1.2 pF: holds the input to the chip's ground through a supply kick} -60 -100 0 0 0.3 0.3 {layer=8}
N 220 160 220 190 {lab=vss}
N 0 30 0 70 {lab=r1}
N 0 -40 0 -30 {lab=in}
N -20 30 0 30 {lab=r1}
N 0 130 0 140 {lab=out}
N 220 120 220 130 {lab=vss}
C {iopin.sym} -140 -30 0 1 {name=p1 lab=vss}
C {ipin.sym} -140 0 0 0 {name=p2 lab=in}
C {opin.sym} 380 -30 0 0 {name=p3 lab=out}
C {symbols/ppolyf_u_1k.sym} 0 0 2 1 {name=R1 spiceprefix=X model=ppolyf_u_1k m=1 L=9.5u W=1u}
C {symbols/ppolyf_u_1k.sym} 0 100 2 1 {name=R2 spiceprefix=X model=ppolyf_u_1k m=1 L=9.5u W=1u}
C {symbols/nfet_06v0_nvt.sym} 200 160 0 0 {name=C spiceprefix=X model=nfet_06v0_nvt m=12 L=5u W=9u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=3.24p as=3.24p pd=9.72u ps=9.72u}
C {lab_pin.sym} 0 -40 0 0 {name=p4 lab=in}
C {lab_pin.sym} -20 30 0 0 {name=p5 lab=r1}
C {bulk.sym} -20 0 0 1 {name=p6 lab=vss}
C {lab_pin.sym} 0 140 0 0 {name=p7 lab=out}
C {bulk.sym} -20 100 0 1 {name=p8 lab=vss}
C {lab_pin.sym} 220 120 0 0 {name=p9 lab=vss}
C {lab_pin.sym} 180 160 0 0 {name=p10 lab=out}
C {vss_tap.sym} 220 190 0 0 {name=p11 lab=vss}
