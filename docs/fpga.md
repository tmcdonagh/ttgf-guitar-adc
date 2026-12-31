# FPGA build (TT FPGA breakout, iCE40 UP5K)

Build: `fpga/build.sh` (yosys `synth_ice40 -DSYNTH`, `nextpnr-ice40 --freq 12.5 --package sg48 --up5k`
with `~/tools/tt/fpga/tt_fpga_fabricfoxv2.pcf`, `icepack`). Seed defaults to 10 (`SEED=n` to override).
Output `build/tt_um_tmcdonagh_guitar_adc.bin` (untracked; `build/` is gitignored).
The FPGA build uses the digital-only wrapper `src/fpga_stub.v`; `src/project.v` (the mixed-signal ASIC top) defines the same top module name and is excluded from the build.

## Result (2026-12-31, seed 10; debug outputs off unless ui[2] = 1)

| Item | Value |
|---|---|
| nextpnr Max frequency (clk) | 49.16 MHz post-route (PASS at 12.50 MHz) |
| LUTs (ICESTORM_LC) | 1047 / 5280 (19%) |
| BRAM (ICESTORM_RAM) | 0 / 30 |
| DSP (ICESTORM_DSP) | 0 / 8 (multiplier is fabric) |
| sha256 of bin | `e3fa80dd79c7f07555a53c7e16c5c21eee1bc022215c6f2a19b2a76714cc6fe4` |

Earlier images: 2026-11-29 (ADC only, debug outputs always on): 46.35 MHz, 1031 LCs, sha256
`c299d13a1099ba388c44d1bc6daaff8d9da582e65df01ff843fbd411abb3acfe`. Plan 1, with the DAC: 33.05 MHz, 1384 LCs, sha256 `d7d45b3fef9aaea91b7dfb00eae329c28f2ea41a77b405c3e049e073b9328056`.

At 12.5 MHz clk: fs ~ 24.4 kHz, mod_clk 3.125 MHz. All timing derives from clk, nothing rescaled.
The bin is not committed; rebuild and compare the sha256 (yosys/nextpnr are deterministic for a fixed seed).

## Pins (stub top; spec Revision 1 pin map, ADC only)

Package pins come from the TT FPGA top + pcf (ui_in[0..7] = 13,19,18,21,23,25,26,27;
uio[0..7] = 2,4,3,6,9,10,11,12; uo_out[0..7] = 38,42,43,44,45,46,47,48).

| Signal | Dir | Meaning |
|---|---|---|
| ui[0] | in | BCLK |
| ui[1] | in | LRCLK |
| ui[2] | in | debug outputs: 1 = modulator bit on uo[1] and uo[3], 0 = both stay 0 |
| ui[3] | in | external loop bit (adc_bit_int = adc_bit_ext) |
| ui[4] | in | cfg ADC loop: 0 on-chip, 1 external (set ui[2] = 1 too) |
| ui[5..7] | in | unused in the digital stub (analog cfg pins in the real top, Plan 3) |
| uo[0] | out | ADC data |
| uo[1] | out | ADC feedback bit, 0 unless ui[2] = 1 |
| uo[2] | out | spare, driven 0 |
| uo[3] | out | raw modulator bits, 0 unless ui[2] = 1 |
| uo[4] | out | clip LED |
| uo[5] | out | mod_clk (clk/4, debug tap) |
| uo[6..7], uio[*] | out | driven 0 (uio_oe = 0, all inputs) |

## Clock

The codec's clk must come from B7's MCLK (bench, Task 10) at 12.5 MHz, so the I2S BCLK/LRCLK and the
modulator share one clock domain as the ASIC will. Open question from the spec: whether the RP2350 on the
demoboard can leave clk high-Z (so an external source can drive it) is unresolved; the sister project instead
used the RP2350 clock (`clock_frequency = 12500000` in `/config.ini`). Check on the bench.

## Board version check (Step 2)

Checked store.tinytapeout.com 2026-11-28 by fetching the page: it lists a single "FPGA Development Kit"
(EUR 90) with no version string, so the fabricfoxv2 pcf match is NOT confirmed from the store. The sister
project's kit (arrived 2026-11-22, RP2350B demoboard, GPIOMapTTDBv3) built and ran with `tt_fpga_fabricfoxv2.pcf`;
if Thomas buys another or a newer revision, check the board silkscreen/product page for the FabricFox version
before relying on this pcf.
