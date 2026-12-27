v {xschem version=3.4.5 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
T {inbuf: guitar input buffer} -138 -224 0 0 0.5 0.5 {}
T {enable} -20 400 0 0 0.3 0.3 {layer=8}
T {bias switch} 200 100 0 0 0.3 0.3 {layer=8}
T {bias legs: vbn, vcn, vcp, pf, vs} 740 400 0 0 0.3 0.3 {layer=8}
T {native NMOS input pair} 0 1100 0 0 0.3 0.3 {layer=8}
T {PMOS input pair (bottom of the range)} 420 860 0 0 0.3 0.3 {layer=8}
T {folded cascode, x1 = diode side} 1080 1150 0 0 0.3 0.3 {layer=8}
T {output stage, Miller cap} 1800 1100 0 0 0.3 0.3 {layer=8}
T {snubber} 2100 1100 0 0 0.3 0.3 {layer=8}
N 1320 30 1320 50 {lab=rv}
N 1120 1010 1120 1030 {lab=sn1}
N 1340 1010 1340 1030 {lab=sn2}
N 20 -30 20 0 {lab=vdd}
N 20 300 20 330 {lab=vss}
N 420 -30 420 0 {lab=vdd}
N 1580 980 1580 1010 {lab=vss}
N 960 300 960 330 {lab=vss}
N 1700 -30 1700 0 {lab=vdd}
N 600 -30 600 0 {lab=vdd}
N 800 -30 800 0 {lab=vdd}
N 800 300 800 330 {lab=vss}
N 1140 -30 1140 0 {lab=vdd}
N 1140 300 1140 330 {lab=vss}
N 1320 300 1320 330 {lab=vss}
N 1520 300 1520 330 {lab=vss}
N 1520 -30 1520 0 {lab=vdd}
N 1880 -30 1880 0 {lab=vdd}
N 1880 330 1880 360 {lab=svs}
N 130 980 130 1010 {lab=vss}
N 460 720 460 750 {lab=tp}
N 640 720 640 750 {lab=tp}
N 860 720 860 750 {lab=tp}
N 550 590 550 620 {lab=vdd}
N 1120 590 1120 620 {lab=vdd}
N 1340 590 1340 620 {lab=vdd}
N 1880 590 1880 620 {lab=vdd}
N 1880 980 1880 1010 {lab=vss}
N 2160 900 2160 930 {lab=vss}
N 1120 650 1120 700 {lab=f1p}
N 1340 650 1340 700 {lab=f2p}
N 1120 900 1120 950 {lab=f1n}
N 1340 900 1340 950 {lab=f2n}
N 1120 760 1120 840 {lab=x1}
N 1340 760 1340 840 {lab=x2}
N 560 30 600 30 {lab=pb}
N 560 0 560 30 {lab=pb}
N 760 270 800 270 {lab=vbn}
N 760 270 760 300 {lab=vbn}
N 1100 270 1140 270 {lab=vcn}
N 1100 270 1100 300 {lab=vcn}
N 1280 110 1320 110 {lab=vcp}
N 1280 80 1280 110 {lab=vcp}
N 1480 30 1520 30 {lab=pf}
N 1480 0 1480 30 {lab=pf}
N 1840 270 1880 270 {lab=vs}
N 1840 270 1840 300 {lab=vs}
N 800 270 960 270 {lab=vbn}
N 1320 110 1320 270 {lab=vcp}
N 420 30 600 30 {lab=pb}
N 1520 30 1700 30 {lab=pf}
N 40 880 220 880 {lab=tn}
N 460 720 640 720 {lab=tp}
N 2120 790 2160 790 {lab=csn}
N 2120 790 2120 900 {lab=csn}
N 220 30 420 30 {lab=pb}
N 1280 260 1280 300 {lab=vbn}
N 1280 260 1480 260 {lab=vbn}
N 1480 260 1480 300 {lab=vbn}
N 40 880 130 880 {lab=tn}
N 130 880 130 950 {lab=tn}
N 460 720 550 720 {lab=tp}
N 550 650 550 720 {lab=tp}
N 1080 620 1080 660 {lab=pf}
N 1080 660 1300 660 {lab=pf}
N 1300 620 1300 660 {lab=pf}
N 1080 690 1080 730 {lab=vcp}
N 1080 690 1300 690 {lab=vcp}
N 1300 690 1300 730 {lab=vcp}
N 1080 830 1080 870 {lab=vcn}
N 1080 830 1300 830 {lab=vcn}
N 1300 830 1300 870 {lab=vcn}
N 20 30 180 30 {lab=enb}
N 180 0 180 30 {lab=enb}
N 600 30 760 30 {lab=pb}
N 760 0 760 30 {lab=pb}
N 800 30 800 270 {lab=vbn}
N 1140 30 1140 270 {lab=vcn}
N 1520 30 1520 270 {lab=pf}
N 1880 30 1880 270 {lab=vs}
N 1880 650 1880 950 {lab=out}
N 1720 650 1880 650 {lab=out}
N 1720 650 1720 770 {lab=out}
N 1880 650 2160 650 {lab=out}
N 2160 650 2160 730 {lab=out}
N 20 30 20 40 {lab=enb}
N 20 260 20 270 {lab=enb}
N 220 30 220 40 {lab=pb}
N 220 -40 220 -30 {lab=ibias}
N 1580 940 1580 950 {lab=x2}
N 750 300 760 300 {lab=vbn}
N 1480 -10 1480 0 {lab=pf}
N 1090 300 1100 300 {lab=vcn}
N 1280 70 1280 80 {lab=vcp}
N 1270 300 1280 300 {lab=vbn}
N 1320 50 1330 50 {lab=rv}
N 1830 300 1840 300 {lab=vs}
N 1860 360 1880 360 {lab=svs}
N 40 810 40 820 {lab=f1p}
N 40 880 40 890 {lab=tn}
N 220 810 220 820 {lab=f2p}
N 460 780 460 790 {lab=f1n}
N 460 710 460 720 {lab=tp}
N 640 780 640 790 {lab=f2n}
N 860 710 860 720 {lab=tp}
N 1120 700 1130 700 {lab=f1p}
N 1080 610 1080 620 {lab=pf}
N 1340 700 1350 700 {lab=f2p}
N 1120 840 1130 840 {lab=x1}
N 1070 730 1080 730 {lab=vcp}
N 1340 840 1350 840 {lab=x2}
N 1070 870 1080 870 {lab=vcn}
N 1120 950 1130 950 {lab=f1n}
N 1340 950 1350 950 {lab=f2n}
N 1100 1030 1120 1030 {lab=sn1}
N 1320 1030 1340 1030 {lab=sn2}
N 1880 950 1890 950 {lab=out}
N 2110 900 2120 900 {lab=csn}
N 2160 860 2160 870 {lab=vss}
N 1720 830 1720 840 {lab=f2n}
C {iopin.sym} -140 -50 0 1 {name=p1 lab=vdd}
C {iopin.sym} -140 -20 0 1 {name=p2 lab=vss}
C {ipin.sym} -140 10 0 0 {name=p3 lab=in}
C {opin.sym} 2320 -50 0 0 {name=p4 lab=out}
C {ipin.sym} -140 40 0 0 {name=p5 lab=vcm}
C {ipin.sym} -140 70 0 0 {name=p6 lab=en}
C {ipin.sym} -140 100 0 0 {name=p7 lab=gain_sel}
C {ipin.sym} -140 130 0 0 {name=p8 lab=ibias}
C {symbols/pfet_03v3.sym} 0 0 0 0 {name=IEP spiceprefix=X model=pfet_03v3 m=1 L=0.28u W=2u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0.72p as=0.72p pd=2.72u ps=2.72u}
C {symbols/nfet_03v3.sym} 0 300 0 0 {name=IEN spiceprefix=X model=nfet_03v3 m=1 L=0.28u W=1u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0.36p as=0.36p pd=1.72u ps=1.72u}
C {symbols/pfet_03v3.sym} 200 0 0 0 {name=SB spiceprefix=X model=pfet_03v3 m=1 L=0.28u W=10u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=3.6p as=3.6p pd=10.72u ps=10.72u}
C {symbols/pfet_03v3.sym} 400 0 0 0 {name=SU spiceprefix=X model=pfet_03v3 m=1 L=0.28u W=2u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0.72p as=0.72p pd=2.72u ps=2.72u}
C {symbols/nfet_03v3.sym} 1560 980 0 0 {name=SX spiceprefix=X model=nfet_03v3 m=1 L=0.28u W=2u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0.72p as=0.72p pd=2.72u ps=2.72u}
C {symbols/nfet_03v3.sym} 940 300 0 0 {name=SN spiceprefix=X model=nfet_03v3 m=1 L=0.28u W=2u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0.72p as=0.72p pd=2.72u ps=2.72u}
C {symbols/pfet_03v3.sym} 1680 0 0 0 {name=SF spiceprefix=X model=pfet_03v3 m=1 L=0.28u W=2u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0.72p as=0.72p pd=2.72u ps=2.72u}
C {symbols/pfet_03v3.sym} 580 0 0 0 {name=PD spiceprefix=X model=pfet_03v3 m=20 L=0.5u W=3.95u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=1.422p as=1.422p pd=4.67u ps=4.67u}
C {symbols/pfet_03v3.sym} 780 0 0 0 {name=PL1 spiceprefix=X model=pfet_03v3 m=1 L=0.5u W=3.95u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=1.422p as=1.422p pd=4.67u ps=4.67u}
C {symbols/nfet_03v3.sym} 780 300 0 0 {name=NB spiceprefix=X model=nfet_03v3 m=1 L=2u W=2.77u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0.9972p as=0.9972p pd=3.49u ps=3.49u}
C {symbols/pfet_03v3.sym} 1120 0 0 0 {name=PL2 spiceprefix=X model=pfet_03v3 m=1 L=0.5u W=3.95u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=1.422p as=1.422p pd=4.67u ps=4.67u}
C {symbols/nfet_03v3.sym} 1120 300 0 0 {name=NVC spiceprefix=X model=nfet_03v3 m=1 L=2u W=0.4u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0.144p as=0.144p pd=1.12u ps=1.12u}
C {symbols/nfet_03v3.sym} 1300 300 0 0 {name=NL3 spiceprefix=X model=nfet_03v3 m=1 L=2u W=2.77u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0.9972p as=0.9972p pd=3.49u ps=3.49u}
C {symbols/ppolyf_u_1k.sym} 1320 0 2 1 {name=RV spiceprefix=X model=ppolyf_u_1k m=1 L=15u W=1u}
C {symbols/pfet_03v3.sym} 1300 80 0 0 {name=PVC spiceprefix=X model=pfet_03v3 m=1 L=1u W=33.33u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=12p as=12p pd=34.05u ps=34.05u}
C {symbols/nfet_03v3.sym} 1500 300 0 0 {name=NL5 spiceprefix=X model=nfet_03v3 m=1 L=2u W=2.77u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0.9972p as=0.9972p pd=3.49u ps=3.49u}
C {symbols/pfet_03v3.sym} 1500 0 0 0 {name=PDF spiceprefix=X model=pfet_03v3 m=1 L=2u W=28u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=10.08p as=10.08p pd=28.72u ps=28.72u}
C {symbols/pfet_03v3.sym} 1860 0 0 0 {name=PL4 spiceprefix=X model=pfet_03v3 m=1 L=0.5u W=3.95u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=1.422p as=1.422p pd=4.67u ps=4.67u}
C {symbols/nfet_06v0_nvt.sym} 1860 300 0 0 {name=NVS spiceprefix=X model=nfet_06v0_nvt m=1 L=3u W=20u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=7.2p as=7.2p pd=20.72u ps=20.72u}
C {symbols/ppolyf_u_1k.sym} 1880 390 2 1 {name=RVS spiceprefix=X model=ppolyf_u_1k m=1 L=15u W=1u}
C {symbols/nfet_06v0_nvt.sym} 20 850 0 0 {name=N1 spiceprefix=X model=nfet_06v0_nvt m=2 L=3u W=20u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=7.2p as=7.2p pd=20.72u ps=20.72u}
C {symbols/nfet_06v0_nvt.sym} 240 850 0 1 {name=N2 spiceprefix=X model=nfet_06v0_nvt m=2 L=3u W=20u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=7.2p as=7.2p pd=20.72u ps=20.72u}
C {symbols/nfet_03v3.sym} 110 980 0 0 {name=NT spiceprefix=X model=nfet_03v3 m=4 L=2u W=2.77u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0.9972p as=0.9972p pd=3.49u ps=3.49u}
C {symbols/pfet_03v3.sym} 440 750 0 0 {name=P1 spiceprefix=X model=pfet_03v3 m=2 L=1u W=20u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=7.2p as=7.2p pd=20.72u ps=20.72u}
C {symbols/pfet_03v3.sym} 660 750 0 1 {name=P2 spiceprefix=X model=pfet_03v3 m=2 L=1u W=20u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=7.2p as=7.2p pd=20.72u ps=20.72u}
C {symbols/pfet_03v3.sym} 840 750 0 0 {name=PS spiceprefix=X model=pfet_03v3 m=4 L=1u W=20u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=7.2p as=7.2p pd=20.72u ps=20.72u}
C {symbols/pfet_03v3.sym} 530 620 0 0 {name=PT spiceprefix=X model=pfet_03v3 m=2 L=0.5u W=3.95u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=1.422p as=1.422p pd=4.67u ps=4.67u}
C {symbols/pfet_03v3.sym} 1100 620 0 0 {name=PF1 spiceprefix=X model=pfet_03v3 m=5 L=2u W=28u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=10.08p as=10.08p pd=28.72u ps=28.72u}
C {symbols/pfet_03v3.sym} 1320 620 0 0 {name=PF2 spiceprefix=X model=pfet_03v3 m=5 L=2u W=28u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=10.08p as=10.08p pd=28.72u ps=28.72u}
C {symbols/pfet_03v3.sym} 1100 730 0 0 {name=PC1 spiceprefix=X model=pfet_03v3 m=1 L=1u W=100u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=36p as=36p pd=100.7u ps=100.7u}
C {symbols/pfet_03v3.sym} 1320 730 0 0 {name=PC2 spiceprefix=X model=pfet_03v3 m=1 L=1u W=100u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=36p as=36p pd=100.7u ps=100.7u}
C {symbols/nfet_03v3.sym} 1100 870 0 0 {name=NC1 spiceprefix=X model=nfet_03v3 m=1 L=0.5u W=20u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=7.2p as=7.2p pd=20.72u ps=20.72u}
C {symbols/nfet_03v3.sym} 1320 870 0 0 {name=NC2 spiceprefix=X model=nfet_03v3 m=1 L=0.5u W=20u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=7.2p as=7.2p pd=20.72u ps=20.72u}
C {symbols/nfet_03v3.sym} 1100 980 0 0 {name=NF1 spiceprefix=X model=nfet_03v3 m=5 L=2u W=2.77u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0.9972p as=0.9972p pd=3.49u ps=3.49u}
C {symbols/nfet_03v3.sym} 1320 980 0 0 {name=NF2 spiceprefix=X model=nfet_03v3 m=5 L=2u W=2.77u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0.9972p as=0.9972p pd=3.49u ps=3.49u}
C {symbols/ppolyf_u_1k.sym} 1120 1060 2 1 {name=RN1 spiceprefix=X model=ppolyf_u_1k m=1 L=10u W=1u}
C {symbols/ppolyf_u_1k.sym} 1340 1060 2 1 {name=RN2 spiceprefix=X model=ppolyf_u_1k m=1 L=10u W=1u}
C {symbols/pfet_03v3.sym} 1860 620 0 0 {name=PO spiceprefix=X model=pfet_03v3 m=20 L=0.5u W=3.95u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=1.422p as=1.422p pd=4.67u ps=4.67u}
C {symbols/nfet_03v3.sym} 1860 980 0 0 {name=NO spiceprefix=X model=nfet_03v3 m=1 L=0.5u W=10u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=3.6p as=3.6p pd=10.72u ps=10.72u}
C {symbols/ppolyf_u_1k.sym} 2160 760 2 1 {name=RSN spiceprefix=X model=ppolyf_u_1k m=1 L=1u W=2u}
C {symbols/nfet_06v0_nvt.sym} 2140 900 0 0 {name=CSN spiceprefix=X model=nfet_06v0_nvt m=2 L=5u W=22u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=7.92p as=7.92p pd=22.72u ps=22.72u}
C {capa.sym} 1720 800 0 0 {name=CC m=1 value=800.0f}
C {lab_pin.sym} 20 40 0 0 {name=p9 lab=enb}
C {lab_pin.sym} -20 0 0 0 {name=p10 lab=en}
C {vdd_tap.sym} 20 -30 0 0 {name=p11 lab=vdd}
C {lab_pin.sym} 20 260 0 0 {name=p12 lab=enb}
C {lab_pin.sym} -20 300 0 0 {name=p13 lab=en}
C {vss_tap.sym} 20 330 0 0 {name=p14 lab=vss}
C {lab_pin.sym} 220 40 0 0 {name=p15 lab=pb}
C {lab_pin.sym} 220 -40 0 0 {name=p16 lab=ibias}
C {bulk.sym} 220 0 0 0 {name=p17 lab=vdd}
C {lab_pin.sym} 380 0 0 0 {name=p18 lab=en}
C {vdd_tap.sym} 420 -30 0 0 {name=p19 lab=vdd}
C {lab_pin.sym} 1580 940 0 0 {name=p20 lab=x2}
C {lab_pin.sym} 1540 980 0 0 {name=p21 lab=enb}
C {vss_tap.sym} 1580 1010 0 0 {name=p22 lab=vss}
C {lab_pin.sym} 750 300 0 0 {name=p23 lab=vbn}
C {lab_pin.sym} 920 300 0 0 {name=p24 lab=enb}
C {vss_tap.sym} 960 330 0 0 {name=p25 lab=vss}
C {lab_pin.sym} 1480 -10 0 0 {name=p26 lab=pf}
C {lab_pin.sym} 1660 0 0 0 {name=p27 lab=en}
C {vdd_tap.sym} 1700 -30 0 0 {name=p28 lab=vdd}
C {vdd_tap.sym} 600 -30 0 0 {name=p29 lab=vdd}
C {vdd_tap.sym} 800 -30 0 0 {name=p30 lab=vdd}
C {vss_tap.sym} 800 330 0 0 {name=p31 lab=vss}
C {lab_pin.sym} 1090 300 0 0 {name=p32 lab=vcn}
C {lab_pin.sym} 1100 0 0 0 {name=p33 lab=pb}
C {vdd_tap.sym} 1140 -30 0 0 {name=p34 lab=vdd}
C {vss_tap.sym} 1140 330 0 0 {name=p35 lab=vss}
C {lab_pin.sym} 1280 70 0 0 {name=p36 lab=vcp}
C {lab_pin.sym} 1270 300 0 0 {name=p37 lab=vbn}
C {vss_tap.sym} 1320 330 0 0 {name=p38 lab=vss}
C {vdd_tap.sym} 1320 -30 0 0 {name=p39 lab=vdd}
C {lab_pin.sym} 1330 50 0 1 {name=p40 lab=rv}
C {bulk.sym} 1300 0 0 1 {name=p41 lab=vss}
C {bulk.sym} 1320 80 0 0 {name=p42 lab=vdd}
C {vss_tap.sym} 1520 330 0 0 {name=p43 lab=vss}
C {vdd_tap.sym} 1520 -30 0 0 {name=p44 lab=vdd}
C {lab_pin.sym} 1830 300 0 0 {name=p45 lab=vs}
C {lab_pin.sym} 1840 0 0 0 {name=p46 lab=pb}
C {vdd_tap.sym} 1880 -30 0 0 {name=p47 lab=vdd}
C {lab_pin.sym} 1860 360 0 0 {name=p48 lab=svs}
C {bulk.sym} 1880 300 0 0 {name=p49 lab=vss}
C {vss_tap.sym} 1880 420 0 0 {name=p50 lab=vss}
C {bulk.sym} 1860 390 0 1 {name=p51 lab=vss}
C {lab_pin.sym} 40 810 0 0 {name=p52 lab=f1p}
C {lab_pin.sym} 0 850 0 0 {name=p53 lab=out}
C {lab_pin.sym} 40 890 0 0 {name=p54 lab=tn}
C {bulk.sym} 40 850 0 0 {name=p55 lab=vss}
C {lab_pin.sym} 220 810 0 0 {name=p56 lab=f2p}
C {lab_pin.sym} 260 850 0 1 {name=p57 lab=in}
C {bulk.sym} 220 850 0 1 {name=p58 lab=vss}
C {lab_pin.sym} 90 980 0 0 {name=p59 lab=vbn}
C {vss_tap.sym} 130 1010 0 0 {name=p60 lab=vss}
C {lab_pin.sym} 460 790 0 0 {name=p61 lab=f1n}
C {lab_pin.sym} 420 750 0 0 {name=p62 lab=out}
C {lab_pin.sym} 460 710 0 0 {name=p63 lab=tp}
C {lab_pin.sym} 640 790 0 0 {name=p64 lab=f2n}
C {lab_pin.sym} 680 750 0 1 {name=p65 lab=in}
C {vss_tap.sym} 860 780 0 0 {name=p66 lab=vss}
C {lab_pin.sym} 820 750 0 0 {name=p67 lab=vs}
C {lab_pin.sym} 860 710 0 0 {name=p68 lab=tp}
C {lab_pin.sym} 510 620 0 0 {name=p69 lab=pb}
C {vdd_tap.sym} 550 590 0 0 {name=p70 lab=vdd}
C {lab_pin.sym} 1130 700 0 1 {name=p71 lab=f1p}
C {lab_pin.sym} 1080 610 0 0 {name=p72 lab=pf}
C {vdd_tap.sym} 1120 590 0 0 {name=p73 lab=vdd}
C {lab_pin.sym} 1350 700 0 1 {name=p74 lab=f2p}
C {vdd_tap.sym} 1340 590 0 0 {name=p75 lab=vdd}
C {lab_pin.sym} 1130 840 0 1 {name=p76 lab=x1}
C {lab_pin.sym} 1070 730 0 0 {name=p77 lab=vcp}
C {bulk.sym} 1120 730 0 0 {name=p78 lab=vdd}
C {lab_pin.sym} 1350 840 0 1 {name=p79 lab=x2}
C {bulk.sym} 1340 730 0 0 {name=p80 lab=vdd}
C {lab_pin.sym} 1070 870 0 0 {name=p81 lab=vcn}
C {lab_pin.sym} 1130 950 0 1 {name=p82 lab=f1n}
C {bulk.sym} 1120 870 0 0 {name=p83 lab=vss}
C {lab_pin.sym} 1350 950 0 1 {name=p84 lab=f2n}
C {bulk.sym} 1340 870 0 0 {name=p85 lab=vss}
C {lab_pin.sym} 1080 980 0 0 {name=p86 lab=x1}
C {lab_pin.sym} 1100 1030 0 0 {name=p87 lab=sn1}
C {bulk.sym} 1120 980 0 0 {name=p88 lab=vss}
C {lab_pin.sym} 1300 980 0 0 {name=p89 lab=x1}
C {lab_pin.sym} 1320 1030 0 0 {name=p90 lab=sn2}
C {bulk.sym} 1340 980 0 0 {name=p91 lab=vss}
C {vss_tap.sym} 1120 1090 0 0 {name=p92 lab=vss}
C {bulk.sym} 1100 1060 0 1 {name=p93 lab=vss}
C {vss_tap.sym} 1340 1090 0 0 {name=p94 lab=vss}
C {bulk.sym} 1320 1060 0 1 {name=p95 lab=vss}
C {lab_pin.sym} 1890 950 0 1 {name=p96 lab=out}
C {lab_pin.sym} 1840 620 0 0 {name=p97 lab=pb}
C {vdd_tap.sym} 1880 590 0 0 {name=p98 lab=vdd}
C {lab_pin.sym} 1840 980 0 0 {name=p99 lab=x2}
C {vss_tap.sym} 1880 1010 0 0 {name=p100 lab=vss}
C {lab_pin.sym} 2110 900 0 0 {name=p101 lab=csn}
C {bulk.sym} 2140 760 0 1 {name=p102 lab=vss}
C {lab_pin.sym} 2160 860 0 0 {name=p103 lab=vss}
C {vss_tap.sym} 2160 930 0 0 {name=p104 lab=vss}
C {lab_pin.sym} 1720 840 0 0 {name=p105 lab=f2n}
