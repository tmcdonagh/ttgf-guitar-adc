v {xschem version=3.4.5 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
T {sc_cmfb: switched-capacitor CMFB of OTA1} -248 -198 0 0 0.5 0.5 {}
T {phi2: refresh CS} 230 -20 0 0 0.3 0.3 {layer=8}
T {phi1: share with CC} 230 170 0 0 0.3 0.3 {layer=8}
N -120 30 -120 150 {lab=ap}
N 120 30 120 150 {lab=ap}
N 520 30 520 150 {lab=bp}
N 760 30 760 150 {lab=bp}
N -120 510 -120 630 {lab=an}
N 120 510 120 630 {lab=an}
N 520 510 520 630 {lab=bn}
N 760 510 760 630 {lab=bn}
N -120 150 120 150 {lab=ap}
N -120 210 120 210 {lab=outp}
N 520 150 760 150 {lab=bp}
N 520 210 760 210 {lab=ctl}
N -120 630 120 630 {lab=an}
N -120 690 120 690 {lab=outn}
N 520 630 760 630 {lab=bn}
N 520 690 760 690 {lab=ctl}
N -120 -30 120 -30 {lab=vcm}
N 520 -30 760 -30 {lab=vbias_ref}
N -120 450 120 450 {lab=vcm}
N 520 450 760 450 {lab=vbias_ref}
N 120 270 290 270 {lab=outp}
N 120 210 120 270 {lab=outp}
N 350 270 520 270 {lab=ctl}
N 520 210 520 270 {lab=ctl}
N 120 750 290 750 {lab=outn}
N 120 690 120 750 {lab=outn}
N 350 750 520 750 {lab=ctl}
N 520 690 520 750 {lab=ctl}
N 120 90 290 90 {lab=ap}
N 120 90 120 150 {lab=ap}
N 350 90 520 90 {lab=bp}
N 520 90 520 150 {lab=bp}
N 120 570 290 570 {lab=an}
N 120 570 120 630 {lab=an}
N 350 570 520 570 {lab=bn}
N 520 570 520 630 {lab=bn}
N -120 210 -120 220 {lab=outp}
N 350 260 350 270 {lab=ctl}
N -120 690 -120 700 {lab=outn}
N 350 740 350 750 {lab=ctl}
N -130 30 -120 30 {lab=ap}
N 350 80 350 90 {lab=bp}
N -130 510 -120 510 {lab=an}
N 350 560 350 570 {lab=bn}
N 80 160 80 180 {lab=phi1b}
N 720 160 720 180 {lab=phi1b}
N 80 640 80 660 {lab=phi1b}
N 720 640 720 660 {lab=phi1b}
N -80 -20 -80 0 {lab=phi2}
N -120 -40 -120 -30 {lab=vcm}
N 560 -20 560 0 {lab=phi2}
N 520 -40 520 -30 {lab=vbias_ref}
N -80 460 -80 480 {lab=phi2}
N -120 440 -120 450 {lab=vcm}
N 560 460 560 480 {lab=phi2}
N 520 440 520 450 {lab=vbias_ref}
C {ipin.sym} -250 -30 0 0 {name=p1 lab=outp}
C {ipin.sym} -250 0 0 0 {name=p2 lab=outn}
C {ipin.sym} -250 30 0 0 {name=p3 lab=vcm}
C {ipin.sym} -250 60 0 0 {name=p4 lab=vbias_ref}
C {opin.sym} 920 -30 0 0 {name=p5 lab=ctl}
C {ipin.sym} -250 90 0 0 {name=p6 lab=phi1}
C {ipin.sym} -250 120 0 0 {name=p7 lab=phi2}
C {ipin.sym} -250 150 0 0 {name=p8 lab=phi1b}
C {ipin.sym} -250 180 0 0 {name=p9 lab=phi2b}
C {iopin.sym} -250 210 0 1 {name=p10 lab=vdd}
C {iopin.sym} -250 240 0 1 {name=p11 lab=vss}
C {capa.sym} 320 270 3 0 {name=CCp m=1 value=200.0f}
C {capa.sym} 320 750 3 0 {name=CCn m=1 value=200.0f}
C {capa.sym} 320 90 3 0 {name=CSp m=1 value=100.0f}
C {capa.sym} 320 570 3 0 {name=CSn m=1 value=100.0f}
C {symbols/nfet_03v3.sym} -100 180 0 1 {name=S1an spiceprefix=X model=nfet_03v3 m=1 L=0.28u W=0.5u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0 as=0 pd=0 ps=0}
C {symbols/pfet_03v3.sym} 100 180 2 1 {name=S1ap spiceprefix=X model=pfet_03v3 m=1 L=0.28u W=0.5u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0 as=0 pd=0 ps=0}
C {symbols/nfet_03v3.sym} 540 180 0 1 {name=S1bn spiceprefix=X model=nfet_03v3 m=1 L=0.28u W=0.5u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0 as=0 pd=0 ps=0}
C {symbols/pfet_03v3.sym} 740 180 2 1 {name=S1bp spiceprefix=X model=pfet_03v3 m=1 L=0.28u W=0.3u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0 as=0 pd=0 ps=0}
C {symbols/nfet_03v3.sym} -100 660 0 1 {name=S1cn spiceprefix=X model=nfet_03v3 m=1 L=0.28u W=0.5u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0 as=0 pd=0 ps=0}
C {symbols/pfet_03v3.sym} 100 660 2 1 {name=S1cp spiceprefix=X model=pfet_03v3 m=1 L=0.28u W=0.5u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0 as=0 pd=0 ps=0}
C {symbols/nfet_03v3.sym} 540 660 0 1 {name=S1dn spiceprefix=X model=nfet_03v3 m=1 L=0.28u W=0.5u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0 as=0 pd=0 ps=0}
C {symbols/pfet_03v3.sym} 740 660 2 1 {name=S1dp spiceprefix=X model=pfet_03v3 m=1 L=0.28u W=0.3u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0 as=0 pd=0 ps=0}
C {symbols/nfet_03v3.sym} -100 0 2 0 {name=S2an spiceprefix=X model=nfet_03v3 m=1 L=0.28u W=0.5u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0 as=0 pd=0 ps=0}
C {symbols/pfet_03v3.sym} 100 0 0 0 {name=S2ap spiceprefix=X model=pfet_03v3 m=1 L=0.28u W=0.5u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0 as=0 pd=0 ps=0}
C {symbols/nfet_03v3.sym} 540 0 2 0 {name=S2bn spiceprefix=X model=nfet_03v3 m=1 L=0.28u W=0.5u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0 as=0 pd=0 ps=0}
C {symbols/pfet_03v3.sym} 740 0 0 0 {name=S2bp spiceprefix=X model=pfet_03v3 m=1 L=0.28u W=0.3u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0 as=0 pd=0 ps=0}
C {symbols/nfet_03v3.sym} -100 480 2 0 {name=S2cn spiceprefix=X model=nfet_03v3 m=1 L=0.28u W=0.5u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0 as=0 pd=0 ps=0}
C {symbols/pfet_03v3.sym} 100 480 0 0 {name=S2cp spiceprefix=X model=pfet_03v3 m=1 L=0.28u W=0.5u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0 as=0 pd=0 ps=0}
C {symbols/nfet_03v3.sym} 540 480 2 0 {name=S2dn spiceprefix=X model=nfet_03v3 m=1 L=0.28u W=0.5u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0 as=0 pd=0 ps=0}
C {symbols/pfet_03v3.sym} 740 480 0 0 {name=S2dp spiceprefix=X model=pfet_03v3 m=1 L=0.28u W=0.3u nf=1 nrd=0 nrs=0 sa=0 sb=0 sd=0 ad=0 as=0 pd=0 ps=0}
C {lab_pin.sym} -120 220 0 0 {name=p12 lab=outp}
C {lab_pin.sym} 350 260 0 1 {name=p13 lab=ctl}
C {lab_pin.sym} -120 700 0 0 {name=p14 lab=outn}
C {lab_pin.sym} 350 740 0 1 {name=p15 lab=ctl}
C {lab_pin.sym} -130 30 0 0 {name=p16 lab=ap}
C {lab_pin.sym} 350 80 0 1 {name=p17 lab=bp}
C {lab_pin.sym} -130 510 0 0 {name=p18 lab=an}
C {lab_pin.sym} 350 560 0 1 {name=p19 lab=bn}
C {lab_pin.sym} -80 180 0 1 {name=p20 lab=phi1}
C {bulk.sym} -120 180 0 1 {name=p21 lab=vss}
C {lab_pin.sym} 80 160 0 0 {name=p22 lab=phi1b}
C {bulk.sym} 120 180 0 0 {name=p23 lab=vdd}
C {lab_pin.sym} 560 180 0 1 {name=p24 lab=phi1}
C {bulk.sym} 520 180 0 1 {name=p25 lab=vss}
C {lab_pin.sym} 720 160 0 0 {name=p26 lab=phi1b}
C {bulk.sym} 760 180 0 0 {name=p27 lab=vdd}
C {lab_pin.sym} -80 660 0 1 {name=p28 lab=phi1}
C {bulk.sym} -120 660 0 1 {name=p29 lab=vss}
C {lab_pin.sym} 80 640 0 0 {name=p30 lab=phi1b}
C {bulk.sym} 120 660 0 0 {name=p31 lab=vdd}
C {lab_pin.sym} 560 660 0 1 {name=p32 lab=phi1}
C {bulk.sym} 520 660 0 1 {name=p33 lab=vss}
C {lab_pin.sym} 720 640 0 0 {name=p34 lab=phi1b}
C {bulk.sym} 760 660 0 0 {name=p35 lab=vdd}
C {lab_pin.sym} -80 -20 0 1 {name=p36 lab=phi2}
C {lab_pin.sym} -120 -40 0 0 {name=p37 lab=vcm}
C {bulk.sym} -120 0 0 1 {name=p38 lab=vss}
C {lab_pin.sym} 80 0 0 0 {name=p39 lab=phi2b}
C {bulk.sym} 120 0 0 0 {name=p40 lab=vdd}
C {lab_pin.sym} 560 -20 0 1 {name=p41 lab=phi2}
C {lab_pin.sym} 520 -40 0 0 {name=p42 lab=vbias_ref}
C {bulk.sym} 520 0 0 1 {name=p43 lab=vss}
C {lab_pin.sym} 720 0 0 0 {name=p44 lab=phi2b}
C {bulk.sym} 760 0 0 0 {name=p45 lab=vdd}
C {lab_pin.sym} -80 460 0 1 {name=p46 lab=phi2}
C {lab_pin.sym} -120 440 0 0 {name=p47 lab=vcm}
C {bulk.sym} -120 480 0 1 {name=p48 lab=vss}
C {lab_pin.sym} 80 480 0 0 {name=p49 lab=phi2b}
C {bulk.sym} 120 480 0 0 {name=p50 lab=vdd}
C {lab_pin.sym} 560 460 0 1 {name=p51 lab=phi2}
C {lab_pin.sym} 520 440 0 0 {name=p52 lab=vbias_ref}
C {bulk.sym} 520 480 0 1 {name=p53 lab=vss}
C {lab_pin.sym} 720 480 0 0 {name=p54 lab=phi2b}
C {bulk.sym} 760 480 0 0 {name=p55 lab=vdd}
