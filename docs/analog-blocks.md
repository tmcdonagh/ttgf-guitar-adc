# Analog blocks: what is designed, simulated and drawn

Summary of Plan 2: every analog block of the ADC, with its limit, its simulated
result and the result after layout. The limits live in `analog/specs.yaml`, the
reasoning in `docs/analog-arch.md`, the full tables in `analog/results/`.

**Nothing here is measured silicon.** "Schematic" is ngspice with the PDK's
transistor models. "Layout" is the same testbench on the netlist extracted
from the drawn layout, with its wiring resistance and capacitance. "-" means not
simulated after layout. Values are the worst of the simulated corners unless noted.

## Status

- All blocks are drawn. Each passes the design-rule check (DRC) and the
  layout-versus-schematic check (LVS) on its own.
- The blocks are placed and wired into one macro, which passes DRC and LVS, and sits in the tile
  next to the digital core ([floorplan](../analog/results/floorplan.png)).
- The complete modulator loop meets its limit in all nine simulated corners, on schematic
  netlists, not extracted ones. **With the drawn wiring and the real clock generator, typical and
  ff, -40 °C miss their limits** ([table](#noise-from-the-digital-core)).
- An earlier version of this page gave whole-macro results that were 4 to 12 dB too good: the score
  of these short records left out the 2nd and 3rd harmonic. Corrected 2026-12-23.
- Two problems found with the real clock generator and the digital core's noise are
  reduced, but not solved ([clock](#the-real-clock-generator), [noise](#noise-from-the-digital-core)).
- **The design is frozen** (2026-12-21): only fixes for real failures. The fix for these misses is
  in progress (2026-12-23).
- **Not ready to submit** until these misses are fixed. The supply wiring outside the tile is
  assumed, and the noise result depends on it.

## Modulator loop (`dsm`)

Transistor-level, 1 kHz at -6 dBFS, noise on, ideal clock phases.
"All-in" adds the amplifier noise conservatively and is the binding number.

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

The digital core draws its supply current in pulses of about 1 ns: 78 pC at every rising and
45 pC at every falling clock edge, from a transistor-level simulation of the whole core
(`analog/sim/core_current.csv`). Through 1 Ω + 1 nH in each supply rail, which is **assumed**,
the tile's supply bounces by about 0.4 V. In the first design that caused strong distortion.

What was wrong, and the fix:

- The loop took its input sample 4.5 ns after a clock edge. `mod_clk` now changes on falling
  clock edges, where the pulse is smaller, and two delay cells in `clkgen` move the sample
  further away from it.
- The input buffer rang at 150-220 MHz for more than 20 ns after each pulse (up to 18 dB of
  peaking). A snubber at its output, a larger Miller capacitor and shorter cascodes damp it. The
  new limit is `inbuf.peaking_db_max`.
- The guitar refers to the board's ground, which the chip's ground bounces against. A small RC
  filter at the input ([infilt](../analog/xschem/png/infilt.png), 20 kΩ and 1.2 pF) keeps the buffer's
  input steady meanwhile. It is about 6 MHz wide, so it does nothing to the sound.

Largest harmonic (2nd or 3rd) at the full ±0.9 V input, from short runs of the wired macro with four input
levels. The method itself resolves about -80 dBc:

| Corner | First design | Now |
|---|---|---|
| typical, 27 °C | -59 dBc | -77 dBc |
| ff, -40 °C | - | -87 dBc |
| ff, 125 °C | - | -78 dBc |
| ss, 125 °C | - | -87 dBc |
| ss, -40 °C | - | -80 dBc |

It depends on the assumed supply wiring. With 0.3 nH and 0.5 Ω the result is -82 to -83 dBc.
With 2 nH it is -71 dBc (typical) and -66 dBc (ff, -40 °C), with 3 nH -67 and -61 dBc.
(These came from versions just before the last clock and buffer changes.)

Longer runs of the wired macro with the real clock generator, a -6 dBFS tone and 64 output
samples ([top_loop.txt](../analog/results/top_loop.txt)). Amplifier noise is off, and a record
this short scatters by 0.9 dB (1 sigma):

| Corner | Core's noise | SNDR | Limit |
|---|---|---|---|
| typical, 27 °C | no | **79.3 dB, fails** | 84 dB |
| typical, 27 °C | yes | **76.0 dB, fails** | 84 dB |
| ss, 125 °C | yes | 84.7 dB | 80 dB |
| ff, -40 °C | yes | **75.3 dB, fails** | 80 dB |

The first design gave 50.7 dB in the second row. The error is distortion, mostly the 2nd harmonic
(-77 to -81 dBc in the failing runs) and at ff, -40 °C also the 4th (-79 dBc). There are two causes:

- **Sampling moment.** The clock edge that starts `mod_clk` also shakes the supply, and the loop takes
  its input sample 6 to 18 ns later, while the input buffer still rings from it. 1 ns of timing moves
  the sampled value by about 12 mV (ff, -40 °C); sampling 10 ns later brings the distortion back to
  its level without the core's noise.
- **Input filter.** Without the core's noise the typical macro has -81 dBc of distortion with the RC
  filter at the input and -91 dBc without it. How the filter causes it is not known yet.

Schematic: [dsm](../analog/xschem/png/dsm.png). `Cp` is the wiring
capacitance assumed at the amplifier inputs, `Rdc` only helps the simulator start;
neither is a drawn component.

## Blocks

| Block | What is checked | Limit | Schematic | Layout |
|---|---|---|---|---|
| **OTA1** [ota_fc](../analog/xschem/png/ota_fc.png) | DC gain over the full swing | ≥ 60 dB | 63.0 dB | - |
| | unity-gain frequency | ≥ 55 MHz | 65.2 MHz | 65.1 MHz ¹ |
| | phase margin | ≥ 60° | 80.8° | 79.4° ¹ |
| | settling to 0.1 % | ≤ 62 ns | 49.1 ns | 41.0 ns ¹ |
| | settling at the lowest bias current | ≤ 66.9 ns ⁶ | 64.4 ns | 65.7 ns ¹ |
| | input noise, 20 Hz-15 kHz | ≤ 11 µV | 10.2 µV | 10.2 µV ¹ |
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
| **Input buffer** [inbuf](../analog/xschem/png/inbuf.png), [inmux](../analog/xschem/png/inmux.png) | distortion, ± 1.2 V | ≤ -80 dB | -92.5 dB | -92.8 dB ³ |
| | peaking of the closed loop | ≤ 3 dB | 1.4 dB | 1.9 dB ⁴ |
| | distortion, ± 0.6 V | ≤ -90 dB | -99.5 dB | -96.3 dB ³ |
| | settling | ≤ 66.9 ns ⁶ | 42.1 ns | 46.2 ns ³ |
| | input noise, 20 Hz-15 kHz | ≤ 12 µV | 8.4 µV | - |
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

⁶ ss 125 °C 3.0 V, the sampling phase. The wiring inside the clock block costs about 1.2 ns. OTA1 itself needs 65.7 ns after layout (+ 0.5 ns guard), so the loop still settles. Ruling R28 (Thomas, 2026-12-21): the limit was 68.3 ns and is now 67.4 ns, and the settling limits that sit 0.5 ns below it went from 67.8 to 66.9 ns. Reworking the clock generator for 0.8 ns was not worth it; the ADC design is frozen.

⁵ The limit is for one 20 pF block; the pieces fill gaps in the floorplan and each has its own ring.

## Area

Drawn area of each block on its own, in µm².

| Block | Drawn | Limit |
|---|---|---|
| loop capacitors | 16,707 | 21,000 |
| references | 7,668 | 8,500 |
| supply decoupling, 20.1 pF in pieces | 7,319 | 6,500 ⁵ |
| input buffer + mux | 6,957 | 7,000 |
| OTA1 | 4,608 | 6,000 |
| probe buffer | 2,871 | 3,000 |
| bias | 2,559 | 3,000 |
| CMFB, both | 1,971 | 2,500 |
| OTA2 | 1,917 | 2,000 |
| clock generator | 2,126 | 2,500 |
| input filter | 1,209 | - |
| switch banks + DAC select | 1,146 | 3,000 |
| comparator | 552 | 1,500 |
| **sum of the blocks** | **57,610** | 66,500 |
| routing and guard rings (allowance, not drawn) | | 12,000 |
| **total** | **about 69,600** | 85,000 budget |

## Open risks for Plan 3

In rough order of importance.

1. **Extra capacitance at OTA1's inputs.** The drawn integrating capacitors add
   about 182 fF per input, and the loop simulation allows 80 fF. The estimate
   is -0.4 dB at typical. Rerun the loop with the extracted value, ss 125 °C first.
2. **The clock window has little margin**: 67.47 ns drawn against 67.4 ns at ss
   125 °C (R28), and the gap between phases 1.58 ns against 1.5 ns at ff -40 °C. The load on each
   phase must stay under the assumed 200 fF.
3. **Noise from the digital core.** Much reduced, but ff, -40 °C still fails with it, see
   [above](#noise-from-the-digital-core). The result also depends on the supply's resistance and
   inductance outside the tile, which are assumed (1 Ω, 1 nH per rail). Tiny Tapeout's real
   values for a GF180 analog tile are the open question.
4. **Voltage drops in shared wires.** The input buffer lost 13 dB of distortion
   margin until its output got a separate sense wire. Supplies, references and
   outputs need the same care at the top level.
5. **Input buffer mismatch.** At full guitar level, random mismatch between its two
   input pairs can raise distortion to -65 dB (3 sigma). Accepted for the first chip.
6. **The reference level error** is close to its limit (14.2 of 15 mV) before any
   top-level wiring resistance.
7. **The VCM pin needs its external 1 µF capacitor.** Without it the VCM noise and
   supply-rejection numbers do not hold.
8. **Long input wire.** The wire from pin `ua[0]` to the input gates needs the
   antenna check.
9. **Whole-macro tone runs cover three corners only** (`analog/sim/top_loop.py`; a run takes about
   a day). The tile passes the Tiny
   Tapeout precheck and top-level LVS.

## Schematics

The xschem schematics in `analog/xschem/` are generated from the blocks'
`netlist()`, so the simulated circuit, the LVS reference and the drawing cannot
drift apart. `analog/xschem/test_schematics.py` checks that xschem's netlist of each
drawing has the same devices, sizes and connections. To open one:

    cd analog/xschem && ../../scripts/tooling/iic.sh xschem dsm.sch

Do not edit the `.sch` files by hand. Change sizes in `analog/blocks/` and positions in
`analog/xschem/make_schematics.py`, then run that script.
