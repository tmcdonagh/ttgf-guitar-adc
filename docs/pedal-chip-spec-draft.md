# Pedal chip for wafer.space: one-page spec (DRAFT)

**Status:** first draft for Thomas to review, 2026-12-22. Lines marked **Q** are open
questions for Thomas. Everything else is a proposal, not a decision.

## What it is

A guitar effects chip for DIY pedal builders. With a few parts around it, the same chip
can be built as a single-effect pedal or as a multi-effect.

- **Single effect:** tie one pin low and that effect is always on. Add a 9 V supply, two
  jacks and a true-bypass footswitch. The other effects are on the chip but stay off.
- **Multi-effect:** one footswitch per effect pin, as in tt26d.

It's like the FV-1 in that builders get a ready-made audio chip with knobs. It differs
in that the effects are built in and picked by pins, with no EEPROM program and no
programming tools.

## Blocks

| Block | Proposal | Where it comes from |
|---|---|---|
| ADC | mono, 2nd-order delta-sigma, 48 kHz, ~84 dB SNDR target, single RC at the input | the Tiny Tapeout GF180 ADC tile (this repo) |
| DAC | delta-sigma bitstream out of a pin plus an RC or op-amp filter; or an on-chip analog DAC | not started; see Q5 |
| DSP | fixed chain: compressor → distortion → tone + gate → phaser → tremolo → delay (+ freeze) | tt26d-guitar-pedal, done and tested in simulation |
| Delay memory | on-chip SRAM, about 1 s at 32 kHz, on a full slot; or an external 64 Mbit PSRAM (SOP-8, $1-2) and a half slot; see Q9 | [delay-memory-sizing.md](delay-memory-sizing.md) |
| Knobs | up to 4 pots read by RC timing (a pot and a capacitor per pin, no ADC) | tt26d |
| Clock | 24.576 MHz crystal or oscillator; sample rate = clk / 512 | tt26d and this ADC |
| Supply | 3.3 V from an LDO off 9 V; the analog supply gets its own filter | this ADC |
| Silicon | a future wafer.space run: full slot (12.9 mm² core) or half slot (4.5–5 mm²), 56 I/O | see the memory doc |

## Pins (about 20 of 56 I/O)

- **Effect enables:** 7, active low, debounced on chip. Tie low for always-on, or wire to
  a footswitch.
- **Knobs:** 4 pins, RC timing. Tie unused ones to GND for the defaults.
- **PSRAM, if external:** 4 pins (SPI) or 6 (QSPI, for reverb).
- **Audio in:** 1 analog pin (guitar, through the input RC).
- **Audio out:** 1–2 pins (the DAC).
- **Clock:** 1 pin.
- **Status LEDs:** clip and PSRAM found.
- **Spares:** an I2S port for an external codec or debugging, and a test mode.

## What the builder adds

- **Single effect:** LDO, crystal, input RC, output filter, two jacks, footswitch, and
  about 10 small parts. With external memory, the PSRAM too if the effect needs delay.
- **Full multi-effect:** add up to 4 pots, one footswitch per effect, and the PSRAM if external.

## Open questions

- **Q1 Effects:** is the tt26d chain the v1 list? Do you want reverb and chorus? Reverb needs
  many memory reads per sample, which favours on-chip memory.
- **Q2 Fixed or programmable:** pins choosing built-in effects, as above, or an FV-1-style
  engine that runs programs from an EEPROM? Programmable is much more work and needs
  builders to have tools. It could be a v2.
- **Q3 Sample rate:** 48 kHz as in tt26d, or 32 kHz like the FV-1? 32 kHz makes memory and
  DSP cheaper and limits the bandwidth to about 15 kHz, which is fine for guitar.
- **Q4 Stereo:** mono in and mono out, or stereo out for chorus and reverb?
- **Q5 DAC:** a bitstream from a pin is the cheapest. Its quality depends on the noise on
  the pad supply, about 70–85 dB, an estimate not yet simulated. An on-chip analog DAC
  is cleaner, but it's another Tiny Tapeout-style test first.
- **Q6 Packaging:** Run 3 lists no QFN, only bare dies or chip-on-board ($1.50/die extra).
  What do builders get: a small module PCB with the chip bonded on, or a packaged part
  from another service?
- **Q7 Price and quantity:** a run gives 1,000 dies. What price per chip do you want, and
  who tests and sorts them?
- **Q8 Run timing:** Run 3 closed on 2026-12-16 and no later run was listed on 2026-12-22.
  When is the next one, and what will the slots cost?
- **Q9 Memory:** on chip (full slot, no extra part, about $1-2 more per chip, relies on a
  community SRAM block that is only partly proven) or an external RAM chip (half slot)?

## Path from here

1. Tiny Tapeout GF180 ADC tile (frozen; one simulated corner is open), then measure it on
   silicon.
2. DAC test on Tiny Tapeout (Q5).
3. Port the tt26d chain to GF180 with this ADC and a DAC, as a Tiny Tapeout test or
   straight on wafer.space.
4. wafer.space chip: ADC, DAC, DSP and memory.
