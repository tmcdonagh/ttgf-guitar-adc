# Digital area on GF180 cells (Task 4 early estimate; Task 8 as-built at the end)

Tool: `scripts/area_gf.sh <top> <files...>` (yosys `synth -flatten`, `dfflibmap`, `abc`, `stat -liberty`; generic, no timing-driven sizing, no buffers/CTS/fill).

Liberty (tt, 25 C, 3.3 V, 7-track 5 V-family cell library, the same SCL as the Task 1 macro harden):
`~/.ciel/ciel/gf180mcu/versions/54435919abffb937387ec956209f9cf5fd2dfbee/gf180mcuD/libs.ref/gf180mcu_fd_sc_mcu7t5v0/lib/gf180mcu_fd_sc_mcu7t5v0__tt_025C_3v30.lib`

## GF-vs-SKY scale (B7 sanity check)

B7 `tt_um_tmcdonagh_guitar_pedal` (src/*.v): **127,003 um^2** on GF180 vs 40,227 um^2 on sky130 generic = **3.16x**.
(Apply ~3.2x to any sky130-derived number.)

## Block estimate (throwaway `scripts/area_estimate.v`)

| Block | um^2 |
|---|---|
| CIC3 R=32 (3 integrators + 3 combs + comb delays, 17-bit) | 24,692 |
| DAC delta-sigma (23-bit interpolator, V1=26, V2=28 bits, 3/4 shift-subtract) | 20,958 |
| Serial multiplier (B7 `mult.v` 17x12, as-is) | 7,701 |
| HB1 (11x16 delay line, 32-bit acc, tap mux/ROM) + HB2 (19x16) + step FSM, by difference | ~83,100 |
| **Total (est_top)** | **136,454** |

Assumptions: HB stages use a symmetric pre-add feeding one shared multiplier; coefficient "ROM" is a stand-in XOR of the counter (real ROM is probably a bit larger); no output registers/IO sync, no I2S/SPI/config logic, no dither (none in model); B7's multiplier is 17x12, whereas Q15 coefficients and 16-bit samples would want ~17x16 (a few % more); no hold/clock-tree/buffer overhead from place-and-route. See the uncertainty section below: treat as +-20%, central about 140-145k.

## Budget arithmetic

DEF DIEAREA (tt-support-tools @ 7d2d2ef `tech/gf180mcuD/def/analog/`, 2000 DBU/um; the non-`_pgvaa` variants):
- 2x2: `tt_analog_2x2.def` DIEAREA (0 0) (1422400 650720) = 711.20 x 325.36 um = 231,396.03 um^2 = 0.231 mm^2
- 3x2: `tt_analog_3x2.def` DIEAREA (0 0) (2151520 650720) = 1075.76 x 325.36 um = 350,009.27 um^2 = 0.350 mm^2
(Earlier revisions of this file said 231,402 / 350,017 um^2, an arithmetic slip; the percentages below are unchanged at this precision.)

| | 2x2 | 3x2 |
|---|---|---|
| Digital cell area 136,454 um^2 | 59.0% | 39.0% |
| Macro footprint at 60% utilization (227,423 um^2) | 98.3% | 65.0% |
| Left for analog + routing, at 60% util | ~4,000 um^2 | ~122,600 um^2 |

## Uncertainty and conclusion

The estimate has biases in both directions.
- Over-built (about 8-15k um^2): modulo-indexed 11:1 / 19:1 tap muxes (`dl[k % NT]`), a separate 32-bit accumulator per HB although the multiplier is shared, and about 591 enable mux2s on the dffrnq delay-line flops.
- Under-built (about +15-35k um^2): no I2S/config/synchronizers/output registers, an XOR stand-in for the coefficient ROM, the 17x12 multiplier instead of 17x16, and no CTS/buffering.

Net: treat 136k as +-20%, central about 140-145k. The design has 860 dffrnq_1 flops (about 74.6 um^2 each, about 64.2k um^2, 47% of the total), so storage dominates.

At 60% utilization the digital macro is about 0.23-0.24 mm^2 (98-103% of the 2x2 die before analog). 2x2 is marginal and 3x2 is comfortable (65-70%).

Cheap area levers for the real RTL:
- Non-reset flops for data delay lines (plain dff instead of dffrnq).
- Circulating or fixed-pointer HB storage instead of muxed taps.
- One shared accumulator across HB1 and HB2.

## As built (Task 8: `codec_core`, real RTL; re-measured at the final review)

`scripts/area_gf.sh codec_core src/codec_core.v src/i2s_slave.v src/decim.v src/dac_dsm.v src/mult.v` (same generic flow, flattened):

| Block | um^2 |
|---|---|
| `decim` (CIC3 + HB1/HB2 + rings, includes its `codec_mult` 6,847) | 71,335 |
| `dac_dsm` (`scripts/area_gf.sh dac_dsm src/dac_dsm.v`) | 26,555 |
| `i2s_slave` | 6,032 |
| `codec_core` glue (clk/4 divider, cfg sync, modulator bit, 11-bit clip counter), by difference | ~196 |
| **`codec_core` total** | **104,118** |

Final-review change: `dac_dsm` now runs from reset (the `run` flag is gone, `ncnt` resets to 256 so the first mod_ce is a silent load of 0), so the DAC idles at the 50 % stream instead of -FS before the first I2S word. That moved `dac_dsm` from 26,742 to 26,555 um^2 and `codec_core` from 105,403 to 104,118 um^2 (the flattened total dropped by more than the block, so the "glue by difference" figure is only indicative: yosys/abc optimise across the flattened hierarchy). Flops: 519 dffq + 290 dffrnq + 9 dffsnq.

That is **23.7 % below the 136,454 um^2 estimate** (the Task 7 levers worked: non-reset ring flops, one shared multiplier, polyphase storage).
Budget arithmetic with the 2x2 die of 231,396 um^2: cells alone are 45.0 % of the 2x2 (29.7 % of the 3x2); at 60 % utilization the macro is 173.5k um^2 = 75.0 % of the 2x2, leaving about 57.9k um^2 for analog and routing.

Margin (digital margin = max cells for 2x2 at 60 % utilization / as-built - 1):

| Analog point (docs/study.md) | analog um^2 | max cells for 2x2 = 0.6 x (231,396 - analog) | margin |
|---|---|---|---|
| 500 fF, m = 4 (recommended) | 29,338 | 121.2k | +17.1k um^2, **16.4 %** |
| 500 fF, m = 8 (if Plan 2 needs a bigger first op-amp) | 43,522 | 112.7k | +8.6k um^2, **8.3 %** |

Place-and-route buffers and the clock tree are not included and typically add 5-15 %, so at m = 8 the margin is about gone, and even at m = 4 it is modest. The m = 4 settling margin is itself thin (m = 4 is only ~19 % above the 3.35 settling minimum, linear settling only, slew unchecked, and the switch non-overlap gaps eat into the 81 ns half-period), so m = 8 is a real possibility. At +20 % digital (124.9k) the 2x2 fits at 60 % utilization only if the analog is below ~23.2k um^2.

**Recommendation (superseded):** see "Trial harden" below: 2x2 confirmed.

## Trial harden of `codec_core` (R22b, 2026-11-29)

`scripts/harden_macro.sh codec_core` (config `macro/codec_core/config.json`): LibreLane 3.0.14, gf180mcuD 7-track, clk period 80 ns (12.5 MHz), routing Metal1-Metal3 only (as the spike), repair at the slow corner (`DEFAULT_CORNER` nom_ss_125C_3v00) plus `RUN_POST_GRT_DESIGN_REPAIR`. Region height 301.84 um (77 rows); width swept.

Post-route cell area (excluding fill), 180k region:

| Class | um^2 |
|---|---|
| Logic (combinational + flops + inverters) | 108,419 |
| Timing-repair buffers | 10,212 |
| Clock tree | 4,465 |
| Tap + endcap | 5,132 |
| **Total** | **128,268** (+23 % over the 104,118 synthesis figure; overhead 18 % of logic, above the 5-15 % allowance) |

Region sweep (same netlist):

| Region (um) | Area um^2 | Result |
|---|---|---|
| 673.12 x 301.84 | 203,175 | PASS |
| 596.40 x 301.84 | 180,017 | **PASS (design point)**: DRC 0, LVS 0, antenna 0, setup WNS +25.6 ns (ss 125C), hold +0.08 ns |
| 561.68 x 301.84 | 169,537 | PASS (smallest that routes) |
| 533.68 x 301.84 | 161,086 | FAIL: global-route congestion (3 layers) |
| 502.32 / 474.32 x 301.84 | 151.6k / 143.2k | FAIL: detailed placement |

So the binding limit is routing on three layers at ~165k um^2, not cell area. The study's "0.6 x (die - analog)" rule was pessimistic about density and optimistic about overhead; the two roughly cancel.

> Superseded for the region and analog room by "ADC-only harden" below (137,253 um^2 region, ~94.1k um^2 left for analog); this section is the 80 ns, DAC-included trial.

**2x2 verdict: GO.** With the 180k design point (about 8 % above the routing cliff), the 2x2 (231,396 um^2) leaves **~51.4k um^2** for analog, routing channels and guard rings, against 29.3k (m = 4, recommended) or 43.5k (m = 8). The real constraint moves to floorplan shape: a 596 x 302 um digital block leaves a ~115 um wide full-height strip (or an L) for the analog, which Plan 2/3 must check against the analog pin positions on the template.

Residual sign-off items for the final harden (not blocking TT precheck): ~210 max-slew pins at the ss corner (worst ~3.7 ns vs 3.0 ns limit, down from 692 / 7.6 ns before slow-corner repair), 42 max-fanout on CTS leaf buffers (fanout limit 10), 1 max-cap on the clock root buffer. Tune CTS (`CTS_*` buffer/fanout settings) and `MAX_TRANSITION_CONSTRAINT` / repair margins in Plan 3.

## ADC-only harden (Plan 2 Task 2, 2026-11-29)

Spec Revision 1 drops the on-chip DAC: `codec_core` no longer instantiates `dac_dsm` (kept in the repo for a later project), and the I2S slave's receive side has no input (pruned by synthesis). The decimator is pipelined for the silicon clock, MCLK 24.576 MHz (`CLOCK_PERIOD` 40.69; the trial above ran at 80 ns). Same flow and settings as the trial plus `EXTRA_EXCLUDED_CELLS ["gf180mcu_fd_sc_mcu7t5v0__dly*"]` (docs/flow-notes.md gotcha 13).

Synthesis (`scripts/area_gf.sh codec_core src/codec_core.v src/i2s_slave.v src/decim.v src/mult.v`): **83,523 um^2** (decim incl. codec_mult 77,113, of which ~5.8k are the new pipeline registers; codec_mult 6,847; i2s_slave stand-alone 6,032 incl. the receive side that is pruned in codec_core). Flops: 566 dffq + 195 dffrnq + 8 dffsnq.

Post-route cell area at the design point (excluding fill/decap):

| Class | um^2 |
|---|---|
| Logic (combinational + flops + inverters) | 86,825 |
| Repair / IO buffers + antenna diodes | 4,579 |
| Clock tree | 3,969 |
| Tap + endcap | 4,044 |
| **Total** | **99,416** (+19 % over synthesis; utilization 83 %) |

Region sweep (height 301.84 um = 77 rows, widths multiples of 0.56 um; final RTL):

| Region (um) | Area um^2 | Result |
|---|---|---|
| 596.40 x 301.84 | 180,017 | PASS, setup WNS +14.80 ns (max_ss 125C) |
| 454.72 x 301.84 | 137,253 | **PASS (design point)**: DRC 0, LVS 0, antenna 0, setup WNS +13.23 ns (max_ss 125C), +14.23 (nom_ss), nom_tt worst path 13.5 ns, hold +0.095 ns (all corners) |
| 440.16 x 301.84 | 132,858 | PASS, setup WNS +8.34 ns |
| 420.56 x 301.84 | 126,942 | PASS (smallest that routes), but setup WNS only +3.44 ns and 353 max-slew pins |
| 410.48 x 301.84 | 123,899 | FAIL: detailed placement (DPL-0036, in CTS) |
| 400.40 x 301.84 | 120,856 | FAIL: global-route congestion (GRT-0116) |

Design point = 8.1 % above the smallest region that routes (126,942 x 1.08 = 137,097 -> next width 454.72). It is inside the 140k digital budget.

Analog room in the 2x2 (231,396 um^2): 231,396 - 137,253 = **94,143 um^2** for analog, guard rings, decap and routing channels (budget <= 85k analog), up from ~51.4k after the trial. Shape: the 454.72 um wide digital block leaves a ~256 um wide full-height strip (711.20 - 454.72), or an L around the block; Plan 3 places it against the analog pin positions of the template.

## Larger tiles and a mono codec (2026-12-20)

TT has GF180 analog templates for 1x2, 2x2, 3x2 and 4x2 (no analog tile is three high). Above 2x2, TT bills the project as several 1x2 / 2x2 projects, analog pins included (tinytapeout.com/faq).

The 3x2 and 4x2 templates have the height of the 2x2 and the same `clk` and `ua[]` pin positions; the extra width is on the right. So the analog strip can be reused in place, with a new digital harden and new top-level wiring and checks.

**Decision (Thomas): submit the 2x2 ADC first. A codec (ADC + DAC) in 3x2 or 4x2 is a stretch goal.**

Rough fit in 3x2 (350,009 um^2): analog strip 252 x 325.36 = 81,991; digital with `dac_dsm` 180,017 in the 80 ns trial, more at 40.69 ns (not hardened, guess up to ~200k). That leaves about 68-88k um^2 for the DAC output stage, which is not designed, and for routing.
