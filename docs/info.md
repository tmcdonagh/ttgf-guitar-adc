<!---

This file is used to generate your project datasheet. Please fill in the information below and delete any unused
sections.

You can also include images in this folder and reference them in the markdown. Each image must be less than
512 kb in size, and the combined size of all images must be less than 1 MB.
-->

## How it works

A mono guitar ADC with I2S output. You plug in a guitar through one capacitor
and two resistors, and read 16-bit samples at 48 kHz from a digital pin.

1. An input buffer (unity gain, high impedance) takes the guitar signal on `ua[0]`.
2. A 2nd-order, 1-bit, fully differential switched-capacitor delta-sigma
   modulator turns it into a stream of bits at 6.144 MHz (`clk` / 4). The
   amplifiers, comparator, clock phases, bias and references are hand-drawn;
   the capacitors are finger capacitors made of ordinary wiring metal.
3. The digital core (RTL, hardened with LibreLane) filters the bits with a CIC
   and a half-band filter down to 48 kHz and sends them as I2S.

**All performance figures are simulations.** At the time of writing the target is
80 dB SNDR or better at -6 dBFS in every process corner; mismatch in the input buffer can
make loud signals (above about 0.9 V peak) worse than that. The results and the open
risks are in `docs/analog-blocks.md` of the repository.

| | |
|---|---|
| Supply | 3.3 V (VDPWR only) |
| Clock | 24.576 MHz on `clk` |
| Input | up to 1.2 V peak around mid-rail; full scale is 1.8 V peak |
| Output | I2S, 48 kHz, 16 bits, same sample in both channels |

## How to test

**Wiring**

| Pin | Connect |
|---|---|
| `ua[2]` | **1 uF to ground. Required**: without it the supply noise gets into the signal. |
| `ua[0]` | guitar through a coupling capacitor (for example 100 nF) and 10 kOhm in series; 1 MOhm from `ua[0]` to `ua[2]` as bias |
| `clk` | 24.576 MHz. A quiet clock matters: jitter becomes noise. |
| `ui[0]` BCLK | `clk` / 8 = 3.072 MHz |
| `ui[1]` LRCLK | `clk` / 512 = 48 kHz, low = left |
| `uo[0]` | I2S data to the receiver |

- **Pull-down resistors.** Remove any on `ua[0]` and `ua[2]`. Even 10 MOhm on both pulls the input
  0.15 V below its middle.
- **Supply.** The references follow the 3.3 V supply, so audio-band noise on it modulates the
  signal: 0.1 mV rms puts noise 90 dB below a loud note, 1 mV 70 dB. Silence stays quiet. Use a
  low-noise regulator.
- **Series resistor.** The 10 kOhm limits the current when the plug is pushed in or the guitar is
  connected to an unpowered chip.

The chip is an I2S slave, but BCLK and LRCLK must be divided from the same
clock as `clk`. A free-running I2S master will drop or repeat samples.
Set `ui[2]` to `ui[6]` low for normal use.

**Start**

1. Apply power and the clock, with `rst_n` low.
2. Wait about 0.3 s while the 1 uF capacitor charges to half the supply.
3. Release `rst_n`. Samples are valid after a few milliseconds.

With no signal the output sits near zero, with a small DC offset. With a 1 kHz sine of
0.9 V peak the output is a sine at half of full scale. `uo[4]` lights an LED for
at least 40 ms when the filter clips. It works only while the I2S clocks run.

**If something does not work**

| Pin | Use |
|---|---|
| `ui[5]` = 1 | Bypass the input buffer. The modulator then takes its signal from `ua[1]`, which needs a low-impedance source (an op-amp) centred on `ua[2]`. |
| `ui[6]` = 1 | Put the first integrator's output on `ua[3]` through a test buffer. Look at it with a x10 probe. |
| `ui[2]` = 1 | Put the modulator's bit on `uo[1]` and `uo[3]`. With `ui[2]` = 0 both stay low, because pins that switch just before each input sample can disturb it. |
| `uo[3]`, `uo[5]` | With `ui[2]` = 1: raw modulator bits and their clock. Filter them in an FPGA or on a computer to test the analog part without the on-chip filter. |
| `ui[4]` = 1 and `ui[2]` = 1 | Ignore the on-chip modulator and take the bits from `ui[3]`. An external op-amp loop gets its feedback bit from `uo[1]` (`docs/bench-fallback.md`). |

## External hardware

- 1 uF capacitor on `ua[2]`
- coupling capacitor, 10 kOhm and 1 MOhm resistors on `ua[0]`
- 24.576 MHz clock, and an I2S master that runs from it (the
  [tt26d guitar pedal](https://github.com/tmcdonagh/tt26d-guitar-pedal) chip, or an FPGA)
- optional: LED with resistor on `uo[4]`, quad op-amp for the fallback loop
