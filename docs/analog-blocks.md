# Analog blocks: what is designed, simulated and drawn

Summary of Plan 2: every analog block of the ADC, with its limit, its simulated
result and the result after layout. The limits live in `analog/specs.yaml`, the
reasoning in `docs/analog-arch.md`, the full tables in `analog/results/`.

**Nothing here is measured silicon.** "Schematic" is ngspice with the PDK's
transistor models. "Layout" is the same testbench on the netlist extracted
from the drawn layout, with its wiring resistance and capacitance. The runs of the whole macro have
its wiring capacitance, but no resistance unless they say so. "-" means not simulated after layout.
Values are the worst of the simulated corners unless noted.

## Status

- All blocks are drawn. Each passes the design-rule check (DRC) and the
  layout-versus-schematic check (LVS) on its own.
- The blocks are placed and wired into one macro, which passes DRC and LVS, and sits in the tile
  next to the digital core ([floorplan](../analog/results/floorplan.png)).
- The complete modulator loop meets its limit in all nine simulated corners, on schematic
  netlists with ideal clocks, not extracted ones. **Those runs are from 2026-12-20 to 2026-12-23**,
  before the four changes below; the staircase tests cover the changed version.
- With the drawn wiring, the real clock generator and the digital core's noise, short tests put
  all nine simulated corners above their limit ([below](#noise-from-the-digital-core)).
  Full-length runs of this version have not been done yet.
- **Reopened on 2026-12-27** for four changes, against effects that the earlier simulations left out
  (transistor mismatch, worst-case flicker noise) or did not explain (2nd harmonic):
  - the input buffer hands over between its two transistor pairs below the signal, not inside it;
  - OTA1 is chopped, which removes its flicker noise and offset;
  - one sampling switch at Cs is half as large, because its charge caused most of the 2nd harmonic;
  - the digital core was hardened again, with a faster `mod_clk`.
- **Last layout round on 2026-12-30:** input protection at `ua[0]`, wider connections where the
  current was too high, and a tap strip between the two macros.
- **Not submitted.** The supply wiring outside the tile is derived from Tiny Tapeout's public files, not measured ([supply model](supply-model.md)).

## Modulator loop (`dsm`)

Transistor-level, 1 kHz at -6 dBFS, noise on, ideal clock phases.
"All-in" adds the amplifier noise conservatively and is the binding number. From 2026-12-20 to
2026-12-23, before OTA1 was chopped and the buffer and the switch at Cs changed.

| Corner | SNDR | All-in | Limit |
|---|---|---|---|
| typical, 27 °C (1024 samples) | 88.1 dB | 85.1 dB | 84 dB |
| ff, 27 °C | 87.8 dB | 84.9 dB | 80 dB |
| ss, 27 °C | 88.6 dB | 85.3 dB | 80 dB |
| fs, 27 °C | 88.5 dB | 85.2 dB | 80 dB |
| sf, 27 °C | 88.6 dB | 85.4 dB | 80 dB |
| ss, -40 °C | 89.0 dB | 86.0 dB | 80 dB |
| ss, 125 °C | 87.6 dB | 84.2 dB | 80 dB |
| ff, -40 °C | 86.9 dB | 84.9 dB | 80 dB |
| ff, 125 °C | 87.4 dB | 84.2 dB | 80 dB |

The corners use 256 output samples each, so one SNDR value scatters by about 0.5 dB
(1 sigma); differences between corners of that size mean nothing.

Other loop checks (typical, schematic netlists):

| Check | Result | Limit |
|---|---|---|
| input common-mode offset +200 mV | -0.8 dB SNDR | ≤ 2.6 dB loss |
| input common-mode offset -200 mV | -0.4 dB SNDR | ≤ 2.6 dB loss |
| recovery, integrators forced to the rails as common mode | 1.5 µs | 20 µs |
| recovery, integrators forced to opposite rails | 4.2 µs | 20 µs |
| recovery after a +3 dBFS input | 6.3 µs | 20 µs |
| real clock generator instead of ideal phases | old generator: -8.9 dB SNDR, failed; new one: see ² | ≤ 3.2 dB loss |
| idle tones at zero input, largest in-band bin | -104.9 dBFS | -100 dBFS |

² See [the real clock generator](#the-real-clock-generator).

### The real clock generator

The corners above use ideal clock phases. With the first clock generator the PMOS half of each
sampling switch turned off about 0.18 ns before the NMOS half. Their charges then do not cancel,
and what is left depends on the input voltage: distortion at -83 dBc.

The drivers of the inverted phases are now half as strong, and a cross-coupled pair of inverters
makes each phase and its inverse switch together. Estimated all-in result, from the distortion of
short runs that include the wiring's load on the clocks:

| Corner | Before | Now | Limit |
|---|---|---|---|
| typical, 27 °C | 81.7 dB | 84.6 dB | 84 dB |
| ss, 125 °C | 78.2 dB | 82.0 dB | 80 dB |
| ff, -40 °C | 75.5 dB | 82.0 dB | 80 dB |

### Noise from the digital core

The digital core draws its supply current in pulses of about 1 ns: 62-65 pC at a rising and 44 pC at
a falling clock edge, from a transistor-level simulation of the whole core
(`analog/sim/core_current.csv`). Through the [supply path](supply-model.md) each pulse shakes the
tile's supply and its ground, and the input buffer needs 10-20 ns to calm down.

What keeps this out of the signal:

- **A quiet cycle.** The core's clock skips one cycle in four, the one around each input sample
  (`src/codec_core.v`). 2.5 and 1.7 pC are left of the two pulses there: four flip-flops, the clock
  buffers in front of the gate, and the logic behind the sampled bit.
- **A damped input buffer.** It used to ring at 150-220 MHz with up to 18 dB of peaking. A snubber
  at its output, a larger Miller capacitor and shorter cascodes hold it under
  `inbuf.peaking_db_max`.
- `mod_clk` changes on falling clock edges, and two delay cells in `clkgen` move the sample further
  away from its own edge.

An RC filter at the input (2026-12-21) was removed again: it added 2nd harmonic of its own, -81 dBc
against -91 dBc without it (typical, core's noise off). How it did that is not known.

Staircase test: the wired macro with the real clock generator, nine input levels over the range of a
-6 dBFS tone, 18 bits each. "All-in" adds the noise of the modulator loop above:

| Corner | Harmonics 2-5 | Core before 2026-12-31 | All-in | Limit |
|---|---|---|---|---|
| typical, 27 °C, 3.3 V | -93.8 dBc | -92.1 dBc | 84.6 dB | 84 dB |
| ff, 27 °C, 3.6 V | -88.5 dBc | -86.5 dBc | 83.3 dB | 80 dB |
| ff, -40 °C, 3.3 V | -91.1 dBc | -89.2 dBc | 84.0 dB | 80 dB |
| ff, -40 °C, 3.6 V | -88.6 dBc | -87.0 dBc | 83.4 dB | 80 dB |
| ff, 125 °C, 3.6 V | -90.6 dBc | -90.7 dBc | 83.3 dB | 80 dB |
| ss, -40 °C, 3.0 V | -90.4 dBc | -92.0 dBc | 84.6 dB | 80 dB |
| ss, 125 °C, 3.0 V | -103.3 dBc | -95.0 dBc | 84.1 dB | 80 dB |
| fs, 27 °C, 3.3 V | - | -88.9 dBc | - | - |
| sf, 27 °C, 3.3 V | - | -93.6 dBc | - | - |

For a macro without any distortion the test itself gives -90 to -97 dBc, depending on the corner:
values below that, and differences of 1 to 2 dB near it, mean little. The core of 2026-12-31 keeps
the two debug outputs still (below); the analog macro is the same. All further staircase results
on this page are from the core before.

The amplifier noise in "All-in" is that of the unchopped OTA1 with average flicker noise. With
chopping, a separate estimate from the noise budget, without distortion, gives 86.4 dB typical, and
85.5 dB with the PDK's worst-case flicker noise. Without chopping that worst case is about 79 dB.

The two skewed corners use an estimated power switch and the typical timing of the core.

**Mismatch.** The same test at typical, 3.3 V, on 30 copies of the macro in which every analog
transistor and large capacitor has a random error (sizes from the PDK; the native transistor's is
assumed): harmonics 2-5 lie between -95.5 and -87.7 dBc, half of the copies below -90.8 dBc. The
worst copy comes to 84.0 dB with the chopped amplifier's noise estimate, 83.4 dB with worst-case
flicker noise, so some chips may miss the 84 dB. Ten copies at ff, -40 °C, 3.6 V lie between -90.3
and -85.2 dBc.

**Other checks**, harmonics 2-5 (all in [staircase.txt](../analog/results/staircase.txt)):

| Check | Result | Without it |
|---|---|---|
| wiring resistance of the whole macro, typical | -92.1 dBc | -92.1 dBc |
| `mod_clk` 1.9 ns later than simulated, ss, 125 °C | -92.8 dBc | -95.0 dBc |
| 10 kΩ in series with the guitar, typical | -90.6 dBc | -92.1 dBc |
| 10 kΩ in series with the guitar, ss, 125 °C | -88.7 dBc | -95.0 dBc |
| supply 1 % lower / higher, typical | -94.6 / -90.1 dBc | -92.1 dBc |

The gain follows the supply one to one: the references are fractions of it.

**Debug outputs.** Since 2026-12-31 `uo[1]` and `uo[3]` stay at 0 unless `ui[2]` = 1. With `ui[2]` = 1
they carry the modulator bit and change about 20 ns before the input sample. The table is for that
mode. Their wires and the multiplexer behind them are estimated at 0.25 pF each. "Pads" adds
two pad drivers with 15 pF each on the core's supply. That is pessimistic: on the TTBOAT26 die the
pads have four supply and eight ground pads of their own
([pad list](https://github.com/TinyTapeout/ttboat26-3d-viewer)). Coupling through the substrate and
the board is not simulated. "One pad, later" leaves `uo[1]` still and lets `uo[3]` change 41 to
122 ns later, at one of the three edges of the gated clock; it also stands for `uo[0]`, which has to
keep switching. The design does not have that change.

| Harmonics 2-5 | typical | ff, -40 °C, 3.6 V | ss, 125 °C, 3.0 V |
|---|---|---|---|
| no load on the outputs | -92.1 dBc | -87.0 dBc | -95.0 dBc |
| 0.25 pF each | -91.4 dBc | -87.5 dBc | -93.6 dBc |
| 0.25 pF each and pads | -86.7 to -92.0 dBc | -79.5 dBc | -90.7 dBc |
| one pad, later | -90.4 to -92.0 dBc | -88.2 to -89.0 dBc | -93.9 dBc |

With 0.5 and 1 pF each it is -91.6 and -91.8 dBc at typical. The ranges come from other delays.
**Open:** an earlier version of the pad model gave -68.5 dBc at typical. Its known fault, 2 pF too
much on the tile's supply, does not explain that.

**Current that follows the signal.** The simulations repeat one period of the core's current, so they miss a part that follows the signal.
Estimated from the netlist at nine input levels: the switched charge changes by up to about 5 % with
the level, and its harmonics are about 0.6 % of it. 10 % more current moves the input by less than the
35 µV the test can resolve (typical), so this part stays around -110 dBc or below. `uo[0]`, even with
its pad on the core's supply, adds about 1 µV.

**Start from 0 V.** At typical, ss -40 °C 3.0 V and ff 125 °C 3.6 V the macro starts and converts
three input levels, with VCM rising together with the supply or later
([powerup.txt](../analog/results/powerup.txt)).

Full-length runs exist only for the previous version: 84.5 dB typical, 80.7 dB at ff, -40 °C and
82.1 dB at ss, 125 °C ([top_loop.txt](../analog/results/top_loop.txt)).

Schematic: [dsm](../analog/xschem/png/dsm.png). `Cp` is the wiring
capacitance assumed at the amplifier inputs, `Rdc` only helps the simulator start;
neither is a drawn component.

## Blocks

| Block | What is checked | Limit | Schematic | Layout |
|---|---|---|---|---|
| **OTA1** [ota_fc](../analog/xschem/png/ota_fc.png) | DC gain over the full swing | ≥ 60 dB | 61.7 dB | - |
| | unity-gain frequency | ≥ 55 MHz | 64.3 MHz | 63.4 MHz ¹ |
| | phase margin | ≥ 60° | 72.8° | 69.6° ¹ |
| | settling to 0.1 % | ≤ 62 ns | 48.2 ns | 39.6 ns ¹ |
| | settling at the lowest bias current | ≤ 66.9 ns ⁶ | 63.2 ns | 64.4 ns ¹ |
| | input noise, 20 Hz-15 kHz, not chopping | ≤ 11 µV | 10.2 µV | 10.2 µV ¹ |
| **OTA2** [ota_fc2](../analog/xschem/png/ota_fc2.png) | unity-gain frequency | ≥ 30 MHz | 70.7 MHz | 63.9 MHz ¹ |
| | settling to 1 % | ≤ 62 ns | 35.0 ns | 26.1 ns ¹ |
| **CMFB** [sc_cmfb](../analog/xschem/png/sc_cmfb.png), [sc_cmfb2](../analog/xschem/png/sc_cmfb2.png) | output common-mode error | ≤ 20 mV | 3.9 mV | - |
| | settling after a 200 mV step | ≤ 3000 ns | 2110 ns | - |
| **Comparator** [cmp](../analog/xschem/png/cmp.png) | decision time at 100 µV | ≤ 5 ns | 0.90 ns | 1.57 ns ¹ |
| | offset | ≤ 20 mV | 0 (symmetric) | about 8 mV ¹ |
| **Switches** [tg](../analog/xschem/png/tg.png) | on-resistance x sampling capacitor | ≤ 1.5 ns | 1.23 ns | - |
| **Clock phases** [clkgen](../analog/xschem/png/clkgen.png), [dacsel](../analog/xschem/png/dacsel.png) | charge-transfer window | ≥ 67.4 ns ⁶ | 68.46 ns ² | 67.47 ns ¹ ⁶ |
| **Bias** [bias](../analog/xschem/png/bias.png) | amplifier gm spread | ± 30 % | -19 / +28 % | - |
| | output current spread | -45 / +110 % | -39 / +90 % | within 1 % of schematic |
| **References** [refs](../analog/xschem/png/refs.png), [refs_cdiff](../analog/xschem/png/refs_cdiff.png), [refs_cvcm](../analog/xschem/png/refs_cvcm.png) | level error under load | ≤ 15 mV | 14.2 mV | - |
| | bit-dependent error | ≤ 0.5 LSB | 0.32 LSB | passes |
| | supply rejection of VCM, 1 kHz | ≥ 30 dB | 43.2 dB | - |
| | noise on VCM | ≤ 3 µV | 0.87 µV | - |
| **Input buffer** [inbuf](../analog/xschem/png/inbuf.png), [inmux](../analog/xschem/png/inmux.png) | distortion, ± 1.2 V | ≤ -80 dB | -88.3 dB | -103.1 dB ³ |
| | peaking of the closed loop | ≤ 3 dB | 1.0 dB | 1.3 dB ⁴ |
| | distortion, ± 0.6 V | ≤ -90 dB | -133.4 dB | -135.9 dB ³ |
| | settling | ≤ 66.9 ns ⁶ | 41.9 ns | 44.7 ns ³ |
| | input noise, 20 Hz-15 kHz | ≤ 12 µV | 7.3 µV ⁷ | - |
| **Input protection** `esdin` | leakage at 125 °C | ≤ 1 nA | 0.005 nA | - |
| | distortion behind 10 kΩ and 110 kΩ, up to 5 kHz | ≤ -90 dB | -102.5 dB | - |
| **Probe buffer** [probebuf](../analog/xschem/png/probebuf.png) | gain error, 0.8-2.4 V | ≤ 2 % | 0.26 % | - |
| | bandwidth into the load | ≥ 1 MHz | 1.33 MHz | - |
| | load on OTA1, on / off | ≤ 20 / 5 fF | 8.2 / 1.5 fF | 18.9 / 4.9 fF ³ |
| **Loop capacitors** | ratio Ci/Cs | 4 | 4 | 4.032 (+0.8 %) |

¹ Fewer corners than the schematic column: typical 27 °C and ss 125 °C
(the clock also at ff -40 °C). So a layout value can look better than the
schematic one. At the same corner, layout is about equal or worse.
² Worst of the full corner grid (ss, 125 °C, 3.0 V) with a 200 fF load on every phase;
table in `analog/results/clockgen.txt`.
³ typical 27 °C, ss 125 °C and ff -40 °C.
⁴ as ³, plus ff 125 °C.

⁶ ss 125 °C 3.0 V, the sampling phase. The wiring inside the clock block costs about 1.2 ns. OTA1 itself needs 64.4 ns after layout (+ 0.5 ns guard), so the loop still settles. Ruling R28 (Thomas, 2026-12-21): the limit was 68.3 ns and is now 67.4 ns, and the settling limits that sit 0.5 ns below it went from 67.8 to 66.9 ns. Reworking the clock generator for 0.8 ns was not worth it.

⁷ With average flicker noise. With the PDK's worst-case flicker noise 13.7 µV typical, 19.2 µV at
ss 125 °C: accepted on 2026-12-28, it costs about 0.2 dB typical and 0.6 dB at ss 125 °C.

⁵ The limit is for one 20 pF block; the pieces fill gaps in the floorplan and each has its own ring.

## Area

Drawn area of each block on its own, in µm².

| Block | Drawn | Limit |
|---|---|---|
| loop capacitors | 16,707 | 21,000 |
| references | 7,668 | 8,500 |
| supply decoupling, 21.3 pF in pieces | 7,803 | 6,500 ⁵ |
| input buffer + mux | 7,037 | 7,300 |
| OTA1 with choppers | 5,165 | 6,000 |
| probe buffer | 2,871 | 3,000 |
| bias | 2,559 | 3,000 |
| CMFB, both | 1,971 | 2,500 |
| OTA2 | 1,917 | 2,000 |
| clock generator | 2,126 | 2,500 |
| chopper clock | 232 | |
| switch banks + DAC select | 1,146 | 3,000 |
| comparator | 552 | 1,500 |
| **sum of the blocks** | **57,754** | 66,500 |
| routing and guard rings (allowance, not drawn) | | 12,000 |
| **total** | **about 69,800** | 85,000 budget |

## Open risks for Plan 3

In rough order of importance.

1. **Extra capacitance at OTA1's inputs.** The drawn integrating capacitors add
   about 182 fF per input, and the loop simulation allows 80 fF. The estimate
   is -0.4 dB at typical. The whole-macro runs above include the extracted value.
2. **The clock window has little margin**: 67.47 ns drawn against 67.4 ns at ss
   125 °C (R28), and the gap between phases 1.58 ns against 1.5 ns at ff -40 °C. The load on each
   phase must stay under the assumed 200 fF.
3. **Noise from the digital core.** Fixed in simulation, see [above](#noise-from-the-digital-core).
   The supply path outside the tile is derived from public files, not
   measured ([supply model](supply-model.md)). At ff, -40 °C this noise also moves the integrators'
   common mode, by 44 mV (first) and 28 mV (second) at 3.3 V; without it both stay within 3 mV. The
   offset is steady and its effect is in the results above: the common-mode feedback samples just
   after one of the core's current pulses, while the supply is still low. It adds no measurable distortion.
4. **Voltage drops in shared wires.** The input buffer lost 13 dB of distortion
   margin until its output got a separate sense wire. Supplies, references and
   outputs need the same care at the top level.
5. **Input buffer mismatch.** Up to 0.9 V peak at 3.3 V the signal no longer reaches the hand-over
   between the two input pairs. Only ± 1.2 V peaks do: with 3 sigma mismatch the distortion there is
   -88.6 dB at worst at 3.3 V, and -67.5 dB at 3.0 V and ss, -40 °C. That was for a 3 sigma step of
   4.47 mV; with the offset of the load transistors it is 6.33 mV, which gives -64.4 dB at 3.0 V.
   The mismatch of the native transistors is assumed; the PDK gives none.
6. **The reference level error** is close to its limit (14.2 of 15 mV) before any
   top-level wiring resistance.
7. **The VCM pin needs its external 1 µF capacitor.** Without it the VCM noise and
   supply-rejection numbers do not hold.
8. **Static discharge at `ua[0]`.** The pin reaches only transistor gates. `esdin`
   (`analog/blocks/esd.py`) adds what the PDK asks for in that case, about 210 Ω and two diodes, but
   nothing here simulates a discharge.
9. **Full-length runs of the whole macro cover a few corners only** (`analog/sim/top_loop.py`; a
   run takes many hours), and none has mismatch. The tile passes the Tiny
   Tapeout precheck and top-level LVS.

## Current in wires and vias

`analog/layout/em.py` compares the DC current of every trunk in the amplifiers, buffers and the bias
block with the PDK's limits (0.18 mA per via, 0.67 mA per µm of wire). Until 2026-12-30 four
connections had a single via beyond its limit at room temperature in normal use, by up to 1.6 x, and more with the probe buffer on (2.9 x
in the bias block's ground). They now have two to four side by side; `analog/layout/test_em.py`
keeps it so. Left as it is: the probe buffer's bias path (0.31 mA through
single vias), which carries current only while `ui[6]` = 1.

## Schematics

The xschem schematics in `analog/xschem/` are generated from the blocks'
`netlist()`, so the simulated circuit, the LVS reference and the drawing cannot
drift apart. `analog/xschem/test_schematics.py` checks that xschem's netlist of each
drawing has the same devices, sizes and connections. To open one:

    cd analog/xschem && ../../scripts/tooling/iic.sh xschem dsm.sch

Do not edit the `.sch` files by hand. Change sizes in `analog/blocks/` and positions in
`analog/xschem/make_schematics.py`, then run that script.
