![](../../workflows/gds/badge.svg) ![](../../workflows/docs/badge.svg)

# Guitar ADC with I2S output (Tiny Tapeout, gf180mcuD analog)

A mono guitar ADC for a Tiny Tapeout GF180 analog project. A guitar input
buffer and a 2nd-order, 1-bit, fully differential switched-capacitor
delta-sigma modulator feed a hardened digital core (`codec_core`: CIC +
half-band decimator, I2S slave) that outputs 48 kHz audio. It replaces the
ADC side of the external codec of the tt26d guitar pedal (B7). Top module
`tt_um_tmcdonagh_guitar_adc`; 2x2 tiles.

The project began as a full codec (`ttgf-codec`). The DAC modulator
(`src/dac_dsm.v`) is kept for a later chip and is not part of this one.

## Status

- **Digital core and models:** done. RTL (`src/`), cocotb tests (`test/`),
  golden models (`model/`), hardened macro, FPGA build (`docs/fpga.md`).
- **Analog circuits:** designed and simulated at transistor level
  (`analog/blocks/`, `analog/results/`), with readable schematics
  (`analog/xschem/`). With perfectly matched transistors and the PDK's average
  flicker noise, the modulator simulates at 85 dB SNDR at the typical corner and
  84 dB or better in the eight others (−6 dBFS, 0.9 V peak).
- **Mismatch and flicker noise:** earlier versions would have done worse on silicon than in those
  simulations. The input buffer now hands over between its two transistor pairs below a 0.9 V peak
  signal, so that their mismatch does not distort it, and the first amplifier is chopped, which
  removes its flicker noise.
- **Analog layout:** every block is drawn and passes DRC and LVS on its own
  (`analog/layout/`). Results per block, area and open risks:
  `docs/analog-blocks.md`.
- **Complete tile:** the analog part and the digital core are placed and wired
  together (`gds/`). The tile passes the Tiny Tapeout precheck, DRC in two
  tools, the antenna check and LVS.
- **Digital noise:** switching noise from the digital core used to distort the signal. The core now
  pauses its clock around each sample; short simulations of the complete analog
  part pass at every corner tested (`docs/analog-blocks.md`).
- **Not done:** a simulation with the drawn wiring and amplifier noise together
  (the noise is added by estimate), and the submission to a shuttle. No silicon exists yet.

## Pointers

- `AGENTS.md`: layout of the repo, build & test commands, conventions.
- `docs/flow-notes.md`: toolchain, harden/assemble/precheck/LVS flow, gotchas.
- `docs/info.md`: Tiny Tapeout datasheet page.
- Spec and design history live outside the repo, in the AI dev archive:
  `projects/ttgf-codec/specs/mono-codec/spec.md` (plus handoffs and
  decisions alongside it).

## AI Usage

This project uses AI heavily. The design, code, tests and documentation were
made with Claude: Opus 5.5 as the controller with Sonnet 5.5 and Opus 5.5
subagents.
