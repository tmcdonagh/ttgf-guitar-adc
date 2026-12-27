# Delay memory for the wafer.space pedal chip: how much fits on GF180?

**Short answer:** 1 s of delay at the FV-1's sample rate fits on a **full** wafer.space slot
with the community 3.3 V SRAM blocks, with about 3-4 mm² left for everything else. It does not
fit on a half slot, unless the samples are compressed to 4 bits. The alternative is an
external RAM chip, as in tt26d-guitar-pedal.

This is arithmetic on published block sizes. Nothing here has been laid out.

## SRAM blocks for GF180

| Block | Library | Supply | Size (µm) | Area | µm² per bit | Status ¹ |
|---|---|---|---|---|---|---|
| 512 × 8 | `gf180mcu_fd_ip_sram` (foundry) | 5 V | 431.86 × 484.88 | 0.209 mm² | 51 | silicon-verified |
| 512 × 8 | `gf180mcu_ocd_ip_sram` (community) | 3.3 V | 301.3 × 321.89 | 0.097 mm² | 24 | partially silicon-verified |
| **1024 × 8** | `gf180mcu_ocd_ip_sram` (community) | 3.3 V | 301.3 × 515.81 | 0.155 mm² | **19** | partially silicon-verified |

¹ As listed in a fork of the wafer.space project template. It does not say which community
sizes have been tested.

## Slots

| Slot | Core area | I/O pads | Run 3 standard price, 1,000 dies |
|---|---|---|---|
| full | 12.92 mm² | 56 | $8,000 |
| half-height | 5.02 mm² | 56 | $5,000 |
| half-width | 4.46 mm² | 56 | $5,000 |
| quarter | 1.73 mm² | 48 | $3,000 |

Run 3 closed on 2026-12-16. No later run was listed on 2026-12-22, so these sizes and
prices are only a guide.

The rest of the chip needs room too: about 0.25 mm² for this ADC with its decimator, and
a guessed 1-2 mm² for the DSP and DAC.

## Delay length against area

Block area only. Spacing, power and routing between the blocks come on top.

| Memory | Foundry 512 × 8 | Community 1024 × 8 | Fits, with the community blocks |
|---|---|---|---|
| 1 s, 16-bit, 48 kHz | 39.4 mm² | 14.6 mm² | no |
| 1 s, 16-bit, 32 kHz | 26.2 mm² | 9.8 mm² | full slot, tight |
| 32K words of 14 bits ² | 23.5 mm² | 8.7 mm² | full slot |
| 1 s, 12-bit, 32 kHz | 19.7 mm² | 7.3 mm² | full slot |
| 1 s, 8-bit companded, 32 kHz | 13.2 mm² | 5.0 mm² | full slot |
| 1 s, 12-bit, 16 kHz (dark delay) | 9.8 mm² | 3.7 mm² | full slot; no room for the rest on a half |
| 1 s, 4-bit ADPCM, 32 kHz | 6.7 mm² | 2.5 mm² | half slot |
| 50 ms, 16-bit, 48 kHz (chorus, flanger) | 2.1 mm² | 0.8 mm² | half slot |

² The FV-1 has 32K words, 1 s at 32.768 kHz. The datasheet text does not give the word
format; one person's measurements suggest 14 bits (sign, 3 exponent, 10 mantissa).

## On-chip or external RAM

| | On chip, full slot | External PSRAM, half slot |
|---|---|---|
| Silicon | $8 per die | $5 per die |
| Extra part | none | APS6404L, $1.13 (1,000+) to $1.91 (one) at LCSC, plus a capacitor |
| Delay | about 1 s | over a minute |
| Random reads per sample at 32 kHz | hundreds: one per clock and block | about 60 at 50 MHz QSPI (estimate) |
| Reverb | plenty of bandwidth | a modest one |
| Risk | community SRAM, partly proven | SPI delay designed in tt26d; QSPI speed of the GF180 pads unchecked |

## Recommendation

1. **Aim for on-chip memory on a full slot** if few parts on the builder's board is the
   priority. It costs about $1-2 more per chip than the external RAM, and gives reverb far
   more memory accesses.
2. **Keep the external PSRAM as the fallback**, and as the way to a cheaper half slot.
3. **Prove the 1024 × 8 community block first**: find out who has measured it, or put one on
   a test chip.

## Sources

- Foundry block sizes: LEF files of [gf180mcu_fd_ip_sram](https://gf180mcu-pdk.readthedocs.io/en/latest/IPs/SRAM/gf180mcu_fd_ip_sram/index.html)
- Community block sizes: LEF files of [gf180mcu_ocd_ip_sram](https://github.com/RTimothyEdwards/gf180mcu_ocd_ip_sram)
- SRAM status: [project template fork](https://github.com/reodon/gf180mcu-project-template)
- Slots: [GF180MCU slot sizes](https://mithro.github.io/gf180mcu-project-template/); prices and dates: [wafer.space](https://wafer.space/)
- [FV-1 datasheet](https://www.mikrocontroller.net/attachment/491484/FV-1.pdf); word format: [fv1testing](https://github.com/ndf-zz/fv1testing)
- [APS6404L at LCSC](https://www.lcsc.com/product-detail/image/APS6404L-3SQR-ZR_C3040877.html)
