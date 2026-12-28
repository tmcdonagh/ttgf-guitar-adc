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
  netlists with ideal clocks, not extracted ones.
- With the drawn wiring, the real clock generator and the digital core's noise, short tests put
  all seven simulated corners above their limit ([below](#noise-from-the-digital-core)).
  Full-length runs of this version are still going.
- **Reopened on 2026-12-27** for four changes, against effects that the earlier simulations left out
  (transistor mismatch, worst-case flicker noise) or did not explain (2nd harmonic):
  - the input buffer hands over between its two transistor pairs below the signal, not inside it;
  - OTA1 is chopped, which removes its flicker noise and offset;
  - one sampling switch at Cs is half as large, because its charge caused most of the 2nd harmonic;
  - the digital core was hardened again, with a faster `mod_clk`.
- **Not submitted.** The supply wiring outside the tile is derived from Tiny Tapeout's public files, not measured ([supply model](supply-model.md)).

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

The digital core draws its supply current in pulses of about 1 ns: 65-69 pC at a rising and 46 pC at
a falling clock edge, from a transistor-level simulation of the whole core
(`analog/sim/core_current.csv`). Through the [supply path](supply-model.md) each pulse shakes the
tile's supply and its ground, and the input buffer needs 10-20 ns to calm down.

What keeps this out of the signal:

- **A quiet cycle.** The core's clock skips one cycle in four, the one around each input sample
  (`src/codec_core.v`). 4.2 and 1.8 pC are left of the two pulses there: four flip-flops, the clock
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

| Corner | Harmonics 2-5 | Before 2026-12-27 | All-in | Limit |
|---|---|---|---|---|
| typical, 27 °C, 3.3 V | -95.0 dBc | -94.0 dBc | 84.7 dB | 84 dB |
| ff, 27 °C, 3.6 V | -88.2 dBc | -85.2 dBc | 83.2 dB | 80 dB |
| ff, -40 °C, 3.3 V | -87.9 dBc | -86.3 dBc | 83.1 dB | 80 dB |
| ff, -40 °C, 3.6 V | -86.7 dBc | -83.8 dBc | 82.7 dB | 80 dB |
| ff, 125 °C, 3.6 V | -92.1 dBc | -87.6 dBc | 83.5 dB | 80 dB |
| ss, -40 °C, 3.0 V | -93.1 dBc | -87.6 dBc | 85.2 dB | 80 dB |
| ss, 125 °C, 3.0 V | -94.4 dBc | -90.2 dBc | 83.8 dB | 80 dB |

The amplifier noise in "All-in" is that of the unchopped OTA1 with average flicker noise. With
chopping, a separate estimate from the noise budget, without distortion, gives 86.4 dB typical, and
85.5 dB with the PDK's worst-case flicker noise. Without chopping that worst case is about 79 dB.

**Mismatch.** The same test at typical, 3.3 V, on eight copies of the macro in which every analog
transistor and large capacitor has a random error (sizes from the PDK; the native transistor's is
assumed): harmonics 2-5 lie between -94.5 and -87.6 dBc, against -95.0 dBc without mismatch. With
the noise estimate above that is 84.0 dB for the worst copy and 85.8 dB without mismatch, or
83.4 and 85.0 dB with worst-case flicker noise.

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
| | input noise, 20 Hz-15 kHz | ≤ 12 µV | 7.3 µV | - |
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
   -88.6 dB at worst at 3.3 V, and -67.5 dB at 3.0 V and ss, -40 °C. The mismatch of the native
   transistors is assumed; the PDK gives none.
6. **The reference level error** is close to its limit (14.2 of 15 mV) before any
   top-level wiring resistance.
7. **The VCM pin needs its external 1 µF capacitor.** Without it the VCM noise and
   supply-rejection numbers do not hold.
8. **Long input wire.** The wire from pin `ua[0]` to the input gates needs the
   antenna check.
9. **Full-length runs of the whole macro cover a few corners only** (`analog/sim/top_loop.py`; a
   run takes many hours), and none has mismatch. The tile passes the Tiny
   Tapeout precheck and top-level LVS.

## Schematics

The xschem schematics in `analog/xschem/` are generated from the blocks'
`netlist()`, so the simulated circuit, the LVS reference and the drawing cannot
drift apart. `analog/xschem/test_schematics.py` checks that xschem's netlist of each
drawing has the same devices, sizes and connections. To open one:

    cd analog/xschem && ../../scripts/tooling/iic.sh xschem dsm.sch

Do not edit the `.sch` files by hand. Change sizes in `analog/blocks/` and positions in
`analog/xschem/make_schematics.py`, then run that script.
