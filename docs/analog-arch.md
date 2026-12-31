# Analog architecture and block budget (Plan 2 Task 3)

This document fixes the shape of the on-chip analog. Each decision lists
the options, the numbers behind the choice, and what it costs if the choice
turns out wrong. Every limit a block test checks is in `analog/specs.yaml`,
which you read with `analog/specs.py::load()`. This document explains where
those numbers come from. If you change a number, change it in the YAML and
update the reasoning here.

Sources: `model/ref_loading.py` (reference loading, op-amp input common
mode), `model/study.py` (noise and area, regenerated into `docs/study.md`),
`model/adc_behav.py` (loop scaling), the `src/codec_core.v` timing
contract, spec Revision 1, and the prior art robertliu4/501-delta-sigma-adc
(the GF180 TT delta-sigma modulator, Apache-2.0, see NOTICE).

**Status: checkpoint for Thomas.** Task 4 continues while you read this. If
you override a decision, Steps 4-6 of Task 3 are re-run before Task 6
starts.

**Your decision on area (Step 6):** the "≥ 30 % of the analog budget
spare" criterion is **met on the study model only** (61 % spare). That
model under-prices this design: it has no FD caps, decap, probe buffer
or guard rings. On this document's block estimate the spare is **27 %**,
and 12 % on the allocation (75k of 85k). With a pessimistic MOM density
(the loop caps grow to ~26k), most of the 10k reserve is gone. Accept
27 %, or ask for cuts. The candidates are the probe buffer (2.5k), the
supply decap (5k), and Ci (a1 = 1/2 would save ~6k of MOM but doubles
the per-side swing). See (f).

## Terms used below

- **FD (fully differential):** every signal is a pair of wires, `p` and
  `n`. The signal is the difference between them. Noise that hits both
  wires the same way is the **common mode (CM)**, and the circuit ignores
  it to first order.
- **VCM:** the mid-rail reference (1.65 V at 3.3 V). It is the "zero" that
  both wires swing around.
- **CMFB (common-mode feedback):** a small loop around each FD op-amp. It
  holds the average of its two outputs at VCM.
- **OTA:** the op-amp type used here (a single-stage transconductance
  amplifier that drives capacitors).
- **Cs, Ci, Cdac:** the capacitors of a switched-capacitor (SC) integrator.
  **Cs** samples the input. **Ci** holds the running sum (the integrator
  state). **Cdac** injects the ±reference that the comparator bit selects
  (the 1-bit feedback DAC). The loop gain per clock is set by Cs/Ci and
  Cdac/Ci.
- **φ1 / φ2:** the two non-overlapping clock phases. φ1 samples and φ2
  integrates. **Non-overlap** is the gap where both are off, so no two
  switches that would short each other are ever on together.
- **Bottom-plate sampling:** the switch on the op-amp side of Cs opens a
  little before the input-side switch (the **advance**). The charge that
  switch injects then hardly depends on the signal. What is left depends on
  the input switch's resistance, which changes with the signal: it was the
  largest source of 2nd harmonic. So that switch of Cs (`Sbv1`) is half the
  size of the others (`tg_s`, 2/4 µm) since 2026-12-27.
- **kT/C:** the thermal noise a switch leaves on a capacitor when it opens.
  Its variance is kT/C, so a bigger C means less noise.
- **dBFS:** level relative to the modulator's full scale (FS).
- **HD3:** the third harmonic of a test tone, relative to the tone (dBc).
- **GBW:** the op-amp's unity-gain frequency. **β (feedback factor):** the
  fraction of the output that feeds back to the op-amp input in φ2. The
  integrator settles with time constant τ = 1/(2π · GBW · β).
- **Settling:** how long the integrator output takes to reach its final
  value, to within `settle_pct`. **Slew:** the part of a large step where
  the op-amp is current-limited. It is a nonlinear error, unlike linear
  settling, which only costs gain.
- **Ratiometric:** the references are taken from VDPWR. A VDPWR change
  scales the reference and the full scale together.
- **MOM / MOS cap:** a metal-finger capacitor (linear, used for signal) or a
  transistor gate used as a capacitor (dense, voltage-dependent, used for
  decap only).

## The architecture in one picture

```
 ua[0] guitar ─▶ inbuf (gain 1, gain_hi 2) ─┐ ui[5] bypass mux
 ua[1] external buffer / observe ───────────┴─▶ Vin+ ; Vin- = VCM
                                  │
        ┌─────────────────────────▼────────────┐ x1  ┌──────────────┐ x2  ┌───────────┐
        │ int1 (FD): Cs 500 fF, Ci 2 pF,       │────▶│ int2 (FD):   │────▶│ StrongARM │─▶ adc_bit_int
        │ Cdac 375 fF per side; OTA1 + SC CMFB │     │ Cs2 125 fF,  │     │ + NOR SR  │   (codec_core)
        └──────────▲───────────────────────────┘     │ Ci2 500 fF,  │     └───────────┘
                   │                                 │ Cdac2 47 fF; │          ▲ cmp_clk
                   │                                 │ OTA2 = OTA1/4│
                   │ adc_fb (codec_core) ────────────┴──────▲───────┘
   VREFP 2.85 / VCM 1.65 / VREFN 0.45 V: 100 uA ppolyf ladder from VDPWR,
   10 pF VREFP-VREFN + 10 pF VCM MOS decap; VCM ─500 Ω─▶ ua[2] (≥ 1 uF on the board)
   beta-multiplier bias (10 uA) ─▶ OTA1 120 uA tail, OTA2 30 uA, inbuf, probebuf
   mod_clk ─▶ clock generator (std cells) ─▶ φ1, φ1 early, φ2, φ2 early, cmp_clk
   x1p ─▶ probebuf (ui[6]) ─▶ ua[3]
```

The loop is the one in `model/adc_behav.py`, bit for bit in order of
operations: a1 = b1 = Cs/Ci = Cdac·spread/(Ci·FS) = 1/4 for int1, and
1/4 (input) and 1/8 (feedback) for int2. It is a full-delay loop. The bit
v[n] is decided from x2[n] and used in φ2 of cycle n.

## Timing: where the 81.4 ns goes

`mod_clk` = clk/4 = 6.144 MHz, so the half period is 81.38 ns.
`codec_core` samples `adc_bit_int` on a rising clk edge, and `adc_fb` changes on
that same edge. `mod_clk` falls half a clk (20.3 ns) later: the loop takes its
input sample there, and by then the supply noise of the digital core's rising
edge has settled. The phases are:

| mod_clk | phase | int1 | int2 | comparator |
|---|---|---|---|---|
| high | φ1 (sample) | Cs1p ← Vin+, Cs1n ← VCM; Cdac1 reset to VCM | Cs2 ← x1 (holds x2) | `cmp_clk` fires shortly after φ1 starts, reads the settled x2, and q latches |
| low | φ2 (integrate) | Cs1 top plates shorted, Cdac1 → VREFP/VREFN chosen by `adc_fb`, charge → Ci | Cs2, Cdac2 → Ci2 | holds q; `codec_core` sampled it half a clk before φ2 |

So the comparator works in φ1. Its result has almost the whole φ1 to reach
`codec_core` (`clockgen.setup_ns_min` = 10 ns of required setup, against
about 45 ns available). Both integrators must settle inside φ2. The φ2
window that OTA1 gets is:

| item | ns | spec key |
|---|---|---|
| half period | 81.38 | `loop.fs_hz` |
| − non-overlap (worst case) | 6 | `clockgen.nonoverlap_ns_max` (50 % points, VDD 3.3 V; min 1.5 at strict points, ruling R16) |
| − bottom-plate advance (worst case) | 4 | `clockgen.advance_ns_max` (50 % points, VDD 3.3 V; min 0.6 at strict points, ruling R16) |
| − comparator decision | 5 | `comparator.t_ns_max` |
| **= OTA1/OTA2 settle window** | **66** (66.38 rounded down); **62** since R23 (the delayed phase also turns on `adv` late: 81.38 − 6 − 2 × 4 − 5 = 62.4) | `ota1.settle_ns_max`, `ota2.settle_ns_max` |

The comparator time comes out of φ2 as the brief asks, even though our
comparator runs in φ1. Treat those 5 ns as margin. It also covers the
`adc_fb` → DAC-switch delay at the start of φ2: `adc_fb` must settle
`clockgen.fb_lead_ns_min` = 1 ns before the φ2 DAC switches close. The DAC
switch is gated by (φ2 AND `adc_fb`). If the select glitched while the
switch was on, a reference would take a bit-dependent kick, which is
exactly the error decision (b) removes.

What OTA1 needs to settle to 0.1 % in 66 ns (62 ns since R23; checked by
`analog/test_specs.py`):

- Load per side about 1.19 pF: Ci in series with (Cs + Cdac + Cp) = 0.70,
  plus Cs2 + Cdac2 = 0.17, CMFB 0.20, probe input 0.02 and output wiring
  0.10 pF. The spec load is `ota1.cl_pf` = 1.3.
- β = Ci/(Ci + Cs + Cdac + Cp) = 2000/3075 = 0.65.
- Worst step: (|u| at −2 dBFS + FS)/4 = 0.81 V differential, 0.40 V per
  side.
- The binding case is **review focus 4 (slow silicon): bias at −50 %**.
  Plan Task 6 requires the OTA to "still settle within the half-period
  budget". That budget is the real φ2 window, 81.38 − 6 − 4 = 71 ns
  (`ota1.settle_half_bias_ns_max`, without the comparator margin), at the
  same 0.1 % (`ota1.settle_half_bias_pct`). A looser accuracy will not
  do. When part of the window is spent slewing, what is left after the
  slew depends on the step size, so it is distortion in int1 (input
  referred), not a gain error.
- **Ruling R21 (Task 8 update):** charge moves only while both phases of
  the pair conduct: p2 (the op-amp-side switch) and p2d (the input side).
  The delayed phase also turns on `adv` after the early one, so the real
  window is T/2 − no − 2·adv. `test_clockgen.test_phi2_window` now measures
  it directly. The worst point is 68.37 ns at ss, 125 °C, 3.0 V; the R16
  formula gave 71.75 ns there. So `clockgen.window_ns_min` = 68.3 and
  `ota1.settle_half_bias_ns_max` = 67.8 (≥ 0.5 ns guard,
  `clockgen.window_guard_ns`). The stress moves from −50 % to the bias
  block's measured low limit, −`bias.i_spread_lo_pct_max` = −45 %. The
  bias block's measured low end is −39.2 %. At the 50 % maximums
  (6 / 4 ns) the corrected formula gives only 67.4 ns, so the measured
  window, not the maxima, is the binding check. The numbers in the
  bullets below are the Task 3/6 −50 % derivation.
- **Ruling R28 (Thomas, 2026-12-21, ADC frozen):** with its drawn wiring
  the clock generator gives 67.47 ns at ss, 125 °C, 3.0 V (68.46 ns on the
  schematic). `clockgen.window_ns_min` goes from 68.3 to 67.4, and
  `ota1.settle_half_bias_ns_max` and `inbuf.settle_ns_max` from 67.8 to
  66.9 (the same 0.5 ns guard). OTA1 settles in 64.4 ns on the schematic
  and 65.7 ns drawn; the input buffer in 42.1 / 46.2 ns. A clock generator
  rework for 0.8 ns was not worth it for the first chip.
- At −50 % bias the slew rate halves, and gm falls to about 0.6×
  (`ota1.gm_half_bias_frac`, an assumption). At gm/ID ≈ 12 the devices
  are in moderate inversion, where gm ∝ I^0.75, worse than the
  strong-inversion √I (0.71×). Sizing for it:
  - Each output of the FD folded cascode slews at I_tail/2 / CL (ruling
    R12). With the 120 µA tail of Task 6 that is 46 V/µs nominal, and
    23 V/µs at half bias, which is 17.6 ns of slew. `ota1.slew_vus_min`
    = 30 V/µs is the worst nominal corner. It is reported only.
  - That leaves 53.4 ns for 6.9 τ, so τ ≤ 7.7 ns at half bias. Then
    GBW ≥ 1/(2π · 7.7 ns · 0.65 · 0.6) = 53 MHz nominal. Spec:
    **`ota1.gbw_mhz_min` = 55 MHz at 1.3 pF** (it was 50 before R12;
    measured 65–100 MHz).
  - Check: 7.4 ns × 6.9 + 17.6 = 69 ns ≤ 71 (`test_specs.py`).
- At nominal bias the same OTA settles in 40.6 ns (τ 4.9 ns, 6.7 ns of
  slew), well inside the 66 ns window. gm = 2π · 50 MHz · 1.3 pF ≈
  410 µS per side, about 34 µA per input device at gm/ID ≈ 12. The
  Task 3 estimate put the tail at 80 µA. Task 6 measured that this is
  too little; see the update below.
- The study's m = 4 point used a reference OTA with gm/ID ≈ 2 (31 µS at
  15 µA). Its "m = 4" means "enough gm". A properly sized folded cascode
  gets the same gm from much less current.
- Task 6's `test_settle_half_bias` asserts these two keys. If gm at half
  bias comes out below 0.6×, the lever is the tail current (cheap), not
  the caps. The Task 8 corner runs (`loop.sndr_db_corner_min`) are the
  loop-level backstop.
- **Task 6 update (measured, `analog/results/ota1.txt`):** a fully
  differential folded cascode slews each output at I_tail/2 / CL, not
  I_tail / CL. At an 80 µA tail it slews at ~30 V/µs per output, and at
  −50 % bias it settled in ~88 ns, which misses the 71 ns window. The OTA
  therefore mirrors `ibn_ota1` (80 µA) into a **120 µA tail**
  (`ota1.tail_mirror_ratio` = 1.5, `ota1.i_tail_ua` = 120). OTA1 now draws
  about 374 µA instead of ~200 µA (OTA2 ~94 µA). The second limit is
  the in-band noise. The pair's W·L is capped by its input capacitance
  (`ota1.cin_ff_max`, which is its share of `loop.cp_ff`), and that cap
  alone leaves the pair at ~6 µV rms of 1/f noise. The measured value is
  7.7–10.2 µV. Ruling R11 therefore set `ota1.noise_uvrms_max` = 11
  (it was 6).

OTA2 (`ota2.scale` = 0.25, so every W and the bias are ×1/4, the same
current density, sharing OTA1's bias voltages) sees a 0.3 pF load with
β ≈ 0.69. It needs only 1 % settling, because int2's errors are shaped by
int1's gain: τ = 7.7 ns at 30 MHz GBW, so 1 % takes 35 ns of the 66,
and about 59 ns at half bias (gm 0.6×) of the 71. Its step is small, so
it barely slews. Tail: 30 µA (1.5 × `bias.i_ota2_ua` = 20 µA, R12).

## Noise budget (−6 dBFS, 1 kHz, 20 Hz–15 kHz)

Full scale is 1.8 V peak differential, so −6 dBFS is a 0.636 V rms signal.
For 84 dB SNR the total noise must stay below 40 µV rms. Each source,
referred to the input (in-band rms):

| source | µV rms | how |
|---|---|---|
| quantization + 16-bit word (noiseless loop) | 18.3 | study: 90.8 dB noiseless ceiling |
| kT/C, both sides, Cs + Cdac | 16.8 | 4kT(1 + Cdac/Cs)/Cs per sample, 1/205 of it in band |
| OTA1 thermal, sampled (folded) | 16.5 | 2 · g² (8/3) kT β/CL, g = (Cs + Cdac + Cp)/Cs = 2.15 |
| OTA1 in-band (incl. 1/f) at spec, × g | 23.7 (18.9 measured, typical) | `ota1.noise_uvrms_max` = 11 µV (R11; was 6 µV → 12.9) |
| input buffer at spec | 12 | `inbuf.noise_uvrms_max` |
| VCM (ladder thermal + 100 µV rms in-band VDPWR), with the 1 µF on ua[2] | ≤ 3 (≈ 1.7) | `refs.vcm_noise_uvrms_max`; **50 µV without the cap** |
| reference ladder (ratiometric, multiplies the signal) | < 0.01 effective | ~1.4 µV on a 2.4 V spread is −125 dB re signal |

The same model (`model.study.arch_noise_params`, through the real
decimator) gives:

| included | SNR −6 dBFS | DR |
|---|---|---|
| kT/C only (the Task 8 test: `loop.sndr_db_typ_min` = 84) | 88.0 dB | 94.0 dB |
| + OTA1 at spec (6 µV, Task 3) | 85.5 dB | 91.6 dB |
| + input buffer at spec | 85.0 dB | 90.9 dB |
| all at 125 °C (corner target 80) | 84.3 dB | 90.1 dB |

Ruling R11 (Task 6) raised the OTA1 noise limit from 6 to 11 µV. The
table above was not re-run through the model. A quadrature estimate from
it gives these SNR values at −6 dBFS:

| case | SNR −6 dBFS |
|---|---|
| OTA1 at its measured typical noise (8.8 µV), with the input buffer at spec | ~84.4 dB |
| OTA1 at the 11 µV limit | ~83.8 dB |
| 125 °C (OTA1 measured 10.2 µV) | ~83.5 dB |

The Task 8 loop test is kT/C only, so it keeps its 4 dB of margin. With
every block at its spec limit, the whole chain lands just under 84 dB at
27 °C. The corner target of 80 dB still holds. Against the study's
87.3 dB (its single-ended, shared-cap model with OTA noise), the
architecture's 85.5 dB is 1.8 dB lower. Most of that, 1.5 dB, is
decision (b)'s price.

## Decisions

### (a) Fully differential loop; the single-ended guitar is sampled against VCM

**Options:**

1. A single-ended loop (the study's model). Half the caps, no CMFB.
2. **An FD loop. Vin+ comes from the guitar buffer and Vin− from VCM, and
   the two Cs1 top plates are shorted together in φ2 (chosen).**
3. An FD loop driven from an on-chip single-ended-to-differential
   converter: a second, inverting buffer, so each side swings ±0.6 V.

**Numbers:**

- 99k µm² of standard cells sit next to the loop and switch at
  24.576 MHz. The decimator rings rotate on every clk, even at idle. In a
  single-ended loop, any coupling into a summing node or into VCM is
  signal. FD rejects it by the circuit's CM rejection (40-60 dB with
  layout mismatch). FD also cancels switch charge injection and even
  harmonics to first order, which a 1-bit loop otherwise has to swallow.
- Area cost: a single-ended loop with the same caps would need 9.2k µm²
  of MOM. FD doubles that to 18.4k µm² at 500 fF/side, and two CMFBs add
  2.5k µm². That still fits (f).
- Sampling a single-ended input against VCM puts the guitar's common mode
  (u/2) onto the Cs plates. If Cs went straight onto the references in φ2
  (shared Cs), that charge would land on OTA1's summing nodes and move its
  **input** CM by −u/2. That is ±0.6 V for a 1.2 V peak guitar
  (`ref_loading.opamp_cm_shift`, tested). Shorting the two Cs1 top plates
  in φ2 moves only the differential charge, so the input CM stays put (0
  in the same test). It also rejects the review-focus-3 case: a ±200 mV
  input CM offset injects no charge.
- Option 3 halves the per-node input swing, but costs a second
  inbuf-class amplifier (~7k µm²) and its noise (+√2 on the buffer
  term), and the two gains must match.

**Cost if wrong:** if the digital turns out not to couple, the FD loop
cost about 12k µm² (9.2k of caps and 2.5k of CMFB) that a single-ended
loop would not need.
The design still fits. If the input-CM handling is wrong, OTA1's input
pair leaves its range on large guitar peaks. That appears as distortion
that rises with level in Task 8's `test_input_cm_offset` and the
−2 dBFS runs.

### (b) Separate Cdac (revises R14: shared Cs = Cdac)

**Options:**

1. Shared Cs/Cdac (R14). One cap, lowest kT/C.
2. **A separate Cdac on a wider reference spread (chosen).** Cdac is reset
   to VCM in φ1 and switched to VREFP or VREFN in φ2. Cdac·(VREFP −
   VREFN) = Cs·FS, so Cdac = 500 · 1.8/2.4 = **375 fF** per side.

**Numbers** (`.venv/bin/python -m model.ref_loading`: FD loop, 6.144 MHz,
Cs 500 fF/side, −6 dBFS tone at 2.72 kHz, 65,536 bits, HD3 read from the
bitstream; ideal references give HD3 −107.6 dBc):

| ladder current, decap per node | slowest τ | shared HD3 | separate HD3 |
|---|---|---|---|
| 30 µA, 100 pF | 4.4 µs (shared) / 3.4 µs | **−51.9 dBc** | −104.1 dBc |
| 30 µA, 10 pF | 451 / 339 ns | −59.2 | −110.0 |
| 100 µA, 100 pF | 1.3 / 1.0 µs | −64.0 | −107.7 |
| 100 µA, 10 pF | 135 / 102 ns | −98.0 | −106.1 |
| 1 mA, 10 pF | 13.5 / 10.2 ns | −109.1 | −106.3 |
| 1 mA, 100 pF | 132 / 101 ns | −107.8 | −105.5 |
| 30 mA (≈ buffered), 10 pF | 0.5 / 0.3 ns | −107.6 | −107.6 |

- With shared Cs, the kick inside a cycle is a linear gain error (v² = 1,
  the prior art's finding). Distortion comes only from the bit-dependent
  residue that survives into the next cycle. That residue is small only
  if the node recovers well inside the half period, or if the ladder is
  stiff enough that even a slow node barely moves (1 mA with 100 pF:
  −107.8 dBc). At our clock that means about 1 mA (3.3 mW) of ladder
  current or a fast reference buffer. At 100 µA, shared gives −64 to
  −98 dBc depending on decap; at 30 µA, −52 to −59 dBc. At a given
  current, more decap makes it worse, because recovery slows down.
- Separate Cdac takes the same charge from each reference every cycle,
  whatever the bit. It is clean at every ladder current and every decap
  value in the table. Reference loading then only shifts the DC (a gain
  error): −10 mV on VREFP and +10 mV on VREFN at 100 µA (`droop()`).
- With a single-ended input, shared Cs cannot use the top-plate short from
  (a), so OTA1's input CM would swing ±0.6 V. Separate Cdac is what makes
  (a) work.
- Price: kT/C power × (1 + Cdac/Cs) = ×1.75 (+2.4 dB), and β drops from
  0.74 to 0.65 (+14 % gm for the same settling). In the loop model that
  costs 1.0 dB with kT/C only (89.0 → 88.0 dB) and 1.5 dB with OTA1 noise
  added (87.0 → 85.5 dB). Area: +1.9k µm² of Cdac MOM.

**Cost if wrong:** if the references could have been made fast cheaply,
we gave away about 1-1.5 dB of SNR. Buying it back with a bigger Cs
(750 fF/side: 88.6 dB with kT/C only, 86.4 dB with OTA1) costs about
+9k µm². If shared had been chosen and the reference were slow on silicon
(the resistor sheet spread is ±20 %, and GF silicon has measured 2-3×
slower than simulation), the loop would be stuck at −60 to −100 dBc of
HD3 with no fix after tapeout.

### (c) References: an unbuffered ratiometric ladder + MOS decap, VCM decoupled on ua[2]

**Options:**

1. **A resistor ladder from VDPWR, with MOS decap (chosen).**
2. A buffered VCM (an op-amp follower) plus ladder taps for VREFP/VREFN.
3. Buffered VREFP/VREFN. Only shared Cs would need these.
4. A bandgap (non-ratiometric) reference.

**Numbers:**

- The ladder is `ppolyf_u_1k`, 33 kΩ total (about 33 squares, under
  1k µm²) at **100 µA** (`refs.i_ladder_ua`). The taps are 3:8:8:3 of
  22 units, giving **VREFP 2.85, VCM 1.65, VREFN 0.45 V** at 3.3 V
  (`loop.vrefp_v`/`vcm_v`/`vrefn_v`). That is a 2.4 V spread, 0.45 V from
  each rail, which the TG switches pass easily.
- 100 µA rather than the prior art's 30 µA: the average Cdac load
  (3.1 µA per reference) then shifts the taps by only ±10 mV (gain
  −0.8 %). At 30 µA the shift would be ±34 mV, and it would vary with the
  R spread and the clock. `refs.tol_mv` = 15 includes this droop.
- With separate Cdac the per-cycle kick is identical every cycle. So the
  decap is not there for linearity (table in (b): 10 pF and 100 pF are
  both clean). It is there to keep the step small and to filter
  high-frequency supply noise. Decap: **10 pF between VREFP and VREFN**
  (an NMOS cap, gate on VREFP, source/drain on VREFN, so it sees 2.4 V
  and runs in strong inversion), **plus 10 pF VCM-to-VSS**. MOS cap is
  about 4 fF/µm² when biased over 1 V (Task 4 measures it), so 20 pF ≈
  5k µm². The difference cap filters the spread itself and does not tie
  VREFN to the noisy VDPWR. Each cap is oriented so it sees more than
  1 V.
- VCM goes out to `ua[2]` through **500 Ω** (`refs.vcm_pad_r_ohm`). The
  pad, its ESD and anything on the board then cannot kick the internal
  node, and an external **≥ 1 µF** cap (`refs.vcm_ext_uf_min`) makes VCM
  quiet at audio frequencies. The model with this pad node gives HD3
  −103.5 dBc.
- Task 5 (review, ruling R8): VCM has **its own high-impedance divider**
  (2 × 100 kΩ, Thevenin 50 kΩ, 16.5 µA), separate from the reference
  ladder. It goes to the pad through a **Kelvin pair**: the divider mid
  point feeds the pad through one 500 Ω, and the internal VCM is taken from
  the pad through the other, which carries no DC current. The reason is
  the shared resistance R_s between the macro pin and the board cap (TT
  routing/mux, ESD, bond wire, package; `refs.pad_path_r_ohm` = 500 Ω
  assumed). Above the RC pole the pin sits on the divider
  R_s / (R_thevenin + R_s): −31 dB with the ladder's 8.25 kΩ mid tap,
  whatever the cap is, but −46 dB (+6 dB from the /2) with 50 kΩ. The pole
  is then ~3 Hz. Measured with R_s: ≥ 43 dB at 1 kHz, ~20 dB at 20 Hz,
  ≤ 1 µV rms in band (`analog/results/refs.txt`).
- **VCM noise enters the input in full. The external cap is mandatory.**
  The guitar is AC-coupled (FR-11), so above about 2 Hz `ua[0]` is the
  guitar measured against board ground. Cs1n samples the on-chip VCM.
  The sampled input is u = Vin − VCM, so VCM noise is signal
  (`ref_loading.simulate` models it this way).
- (Task 3 estimate, superseded by the Task 5 VCM divider above.) VCM is VDPWR/2 through the ladder. With ≥ 1 µF on `ua[2]`, its
  Thevenin of 8.25 kΩ + 500 Ω gives an 18 Hz pole. VDPWR → VCM is then
  ~41 dB down at 1 kHz (spec `refs.vcm_psrr_db_min` = 30). In-band VCM
  noise is ≈ 1.7 µV rms with 100 µV rms of in-band VDPWR noise, plus
  0.05 µV of ladder thermal noise (spec `refs.vcm_noise_uvrms_max` = 3).
- Without the cap, the 10 pF on-chip decap filters only above about
  2 MHz. VDPWR/2 then lands on the input: 100 µV of supply noise gives
  50 µV, more than the whole 40 µV budget.
- A buffered VCM (option 2) costs about 3k µm², ~50 µA and its own noise,
  and stability with a 1 µF load is hard. Nothing here needs a low-Z
  VCM: separate Cdac takes zero net CM charge from VCM, and the CMFBs
  only sample it.
- Ladder noise: VREFP/VREFN have Thevenin ≈ 3.9 kΩ, giving 1.4 µV rms in
  band on the spread. A reference error multiplies the signal, so that is
  −125 dB relative to it: negligible.

**Cost if wrong:** VDPWR noise reaches the ADC by two paths.

1. **Through VCM, additive.** This is the dangerous path, and it rests
   entirely on the external cap on `ua[2]`. If the cap is missing or
   badly placed, VDPWR/2 adds straight to the input (−6 dB). The loop
   noise floor is then set by the TT supply.
2. **Through VREFP − VREFN, as gain modulation (ratiometric).** N µV rms
   of in-band supply noise puts a floor N/3.3 V below the signal. 100 µV
   gives −90 dB re signal, which is fine. Above about 1 mV, large-signal
   SNR suffers.

The TT supply noise is unknown. Fixes if path 2 bites: an RC-filtered
ladder supply (a series R plus a few tens of pF, ~10k µm²), or a bandgap
(a later project).

**Board notes:**
- The demo board's 10 kΩ pull-down jumper on `ua[2]` **must be off**.
  Against the VCM divider's 50 kΩ + 500 Ω Thevenin it drags VCM from
  1.65 V to about 0.27 V, which shifts every input, CMFB and reference CM,
  and the loop stops working.
- Leakage on `ua[2]` (pad ESD, board) moves VCM by 50 mV per µA through
  the 50 kΩ Thevenin. `refs.tol_mv` = 15 allows about 300 nA in total.
- The pull-down on `ua[0]` must be off too: it would load the 1 MΩ
  guitar node. Some boards have 10 MΩ on every analog pin instead: on both pins that is -15.6 mV at
  VCM and -149 mV at `ua[0]`. Remove those as well.
- `ua[3]` (probe) is designed to drive the 10 kΩ.

### (d) Input range: full scale 1.8 V peak differential, input buffer gain 1

**Rule:** a ±1.2 V peak guitar at `ua[0]` must stay at or below −2 dBFS,
the overload onset, at the modulator.

**Numbers:**

- The loop model (ideal, no clipping) holds SNR up to −1 dBFS
  (91.8 dB) and collapses at 0 dBFS (48 dB). So −2 dBFS
  (`loop.overload_dbfs`) leaves 1 dB of margin.
- The references are ratiometric, so FS scales with VDPWR, and the
  binding case is VDD = 3.0 V. FS(3.3 V) ≥ 1.2 V / 10^(−2/20) × 3.3/3.0 =
  1.66 V. Chosen: **FS = 1.8 V** (`loop.fs_vpk_diff`). The guitar peak is
  then −2.7 dBFS at 3.0 V, −3.5 dBFS at 3.3 V and −4.3 dBFS at 3.6 V
  (tested in `test_specs.py`).
- Integrator swing at −2 dBFS: x1 peaks at 0.81 FS = 1.46 V differential,
  ±0.73 V per side (VCM ± 0.73 V). At VDD 3.0 V, x1 scales down with FS
  to ±0.67 V per side. `ota1.swing_vpk_diff` = 1.6 (±0.8 V per side at
  3.0 V, which the prior-art folded cascode reached with ≥ 66 dB of gain).
  x2 peaks at 0.49 FS.
- **Input buffer gain 1** (`inbuf.gain`): a unity follower is the most
  linear and lowest-noise option. A gain below 1 needs an attenuator
  somewhere in a 1 MΩ node, and it lowers SNR referred to the guitar by
  20 log(gain). For example, gain 0.5 with FS 0.9 V is 5 dB worse per
  guitar volt, because the kT/C noise stays while the signal halves.
  `inbuf.gain_hi` = 2 (+6 dB for single coils, FR-13 stretch) maps a
  0.6 V peak to the same 1.2 V.
- Other FS options: 1.6 V fails at 3.0 V (−1.7 dBFS). 2.0 V gives 0.9 dB
  more margin, but Cdac becomes 417 fF (kT/C × 1.83) and x1 grows to
  ±0.81 V per side.

**Cost if wrong:** the hard part moves to the input buffer. A high-Z
follower's input is a gate on `ua[0]`. Whatever the buffer's gain, its
**input** common-mode range must cover the guitar: VCM ± 1.2 V, which is
0.3-2.7 V at VDD 3.0 V (`inbuf.input_vcm_min_v`/`max_v`). That is the
riskiest analog block.

- A complementary rail-to-rail input pair is **not** the plan. Its N/P
  crossover makes an offset step that typically limits unity-gain THD to
  about −70 to −80 dB.
- **Planned target:** a single **native NMOS input pair**,
  `nfet_06v0_nvt`. The gf180mcuD models have it ("6.0V native NMOS",
  vth0 ≈ −0.04 V in sm141064.ngspice). With Vgs ≈ 0 its source sits at
  the gate, so one pair covers about 0.3 V (tail headroom) up to the top
  rail, with no crossover.
  - Costs: a thick-oxide 6 V device has lower gm per µA and higher
    flicker noise, and it needs a long L. Task 4 must add `nfet_06v0_nvt`
    to its gm/ID and flicker sweep.
- **Pass marks** (`specs.yaml`): THD ≤ −80 dB at the full ±1.2 V peak
  (`inbuf.thd_db_max`), which is only reached on the hardest strums, and
  ≤ −90 dB at ±0.6 V (`inbuf.thd_half_db_max`). −90 dB at ±1.2 V stays
  the goal, not the pass mark. Plan Task 9's `test_inbuf_headroom` reads
  `thd_db_max`; it should also check `thd_half_db_max`.
- **Escapes that actually shrink the input-side swing**, if the native
  pair falls short:
  1. A capacitive attenuator ahead of the gate, e.g. 10 pF : 3.3 pF for
     0.75×, with the gate DC-biased through a large on-chip R or the
     tapped external bias. It adds ~2.5 pF of input load (small next to
     a guitar cable), the attenuator's kT/C, and +2.5 dB of buffer noise
     referred to the guitar.
  2. A tapped external bias divider on the board instead of a single
     1 MΩ to VCM. Its thermal noise is ~8 µV rms for a 250 kΩ source,
     against the 12 µV `inbuf` budget.
  3. The existing external-buffer bypass on `ua[1]` (`ui[5]`).
- **Task 9 outcome (`analog/blocks/inbuf.py`):** the native pair alone does
  not cover 0.3-2.7 V at every corner. Its VGS spreads by ~0.65 V over the
  MOS corners and −40..125 °C (+0.47 V at ss/−40 °C, −0.18 V at
  ff/125 °C, at 10 µA). At ss/−40 °C a 0.3 V input would need the pair's
  source below ground. The built buffer therefore adds a PMOS pair that a
  steering transistor switches on only below a voltage `vs`.
  **The hand-over point (changed 2026-12-27).** The two pairs never have
  the same offset (σ 1.5 mV; the native pair's A_VT is assumed), so the
  output makes a small step where the signal crosses `vs`. With the first
  `vs`, an NMOS VGS of 0.66-0.92 V, that point lay inside a 0.9 V peak
  signal: 1σ of mismatch gave -72 to -75 dB THD there. Now `vs` comes from
  a diode made of one unit of the native pair on a resistor. It sits just
  above the voltage where the native pair stops working, at every corner.
  At 0.9 V peak and 3.3 V the signal never reaches it: THD ≤ -128 dB with a
  3σ offset. Only ±1.2 V peaks still cross it (R27,
  `test_inbuf_handover_offset`): worst -70.4 dB at 27 °C, 3σ and 3.0 V (was
  -65.3 dB), and -67.5 dB at ss, -40 °C. The top of the range uses low-VDSAT PMOS folding sources
  (their own diode, gm/ID ~11) whose drains sit ~0.1-0.15 V below VDD
  (R5). FR-13 (gain 2) is deferred per ruling R26: `gain_sel` is tied low
  and inert. Results: `analog/results/inbuf.txt`.
- A gain below 1 by itself (e.g. 0.75 with FS 1.4 V) only shrinks the
  output swing, not the input range. It is not an escape.
- The TG switches must pass 0.3-3.0 V (`switches.vmin_v`/`vmax_v`).

### (e) Bias: a beta multiplier (constant-gm) with a startup circuit

**Options:**

1. **A beta multiplier (chosen):** two mirrored transistors at K:1 area
   with a `ppolyf_u_1k` resistor in one source. It is self-biased and
   needs a startup circuit, because "zero current" is also a stable
   state. The same circuit is usually called a **constant-gm
   reference**: it holds a transistor's gm at about 2(1 − 1/√K)/R, so the
   real choice is what the bias holds constant.
2. A current from a resistor across the supply or a Vgs (I = VDD/R or
   Vgs/R). This holds current, not gm, so OTA speed would track VDD and Vth
   ±10-20 % on top of the R spread.
3. A bandgap-derived (PTAT/CTAT) current. More area, and it holds current
   over temperature, which is the wrong quantity for us.

**Numbers:**

- The loop is limited by settling speed, τ ∝ C/gm. A gm ∝ 1/R bias makes
  τ ∝ RC. Poly R and MOM C both vary but do not track Vth or the
  temperature-driven mobility drift. Current-holding biases would add
  those on top.
- The prior art's beta multiplier (10 µA, M1 10/2 µm, K = 4, 2 × 15.8 µm
  of `ppolyf_u_1k`, weak-PMOS startup) measured −12/+29 % current spread
  over PVT. Spec: `bias.iref_ua` = 10, `bias.spread_pct_max` = 30, and
  startup within ±5 % 50 µs after a 10 µs VDD ramp at all corners and
  temperatures (`bias.startup_us_max`). The mirrored outputs are OTA1
  80 µA, OTA2 20 µA, inbuf 100 µA, and probebuf 300 µA (on only while
  `ui[6]` = 1).
- Rulings R6/R9/R7 (Task 5): `bias.spread_pct_max` = 30 % applies to the
  **gm of a replica of the planned OTA1 input device**, not raw current,
  because SC settling and GBW scale with gm/C, which a beta multiplier
  holds. Replica: pfet_03v3 (a PMOS pair: its flicker corner is ~9× lower
  than NMOS, Task 4), 40 µA per device, gm/ID 12.5, L 0.5 µm
  (`bias.fom_*`), bulk tied to source, fed from `ibn_ota1` through a PMOS
  diode and a 1:1 PMOS tail mirror (the folded-cascode path). All bias and
  refs limits hold over the full cross of 5 MOS × 3 resistor corners.
  Measured: gm −19.3 % / +28.3 %. That needs a **TC-compensated core
  resistor** (ppolyf_u_1k + pplus_u in series, zero net TC). With plain
  poly the replica gm reached +32.7 %, because a constant-gm bias passes R's
  own −0.1 %/K straight into gm. The raw current spreads −39 % / +90 %. It
  is bounded by `bias.i_spread_lo_pct_max` / `i_spread_hi_pct_max`
  (45 / 110).
- **Design inputs for Task 6:** the OTA1 input pair is planned at the
  replica's density and type (PMOS, 40 µA/device, gm/ID ≈ 12.5, L 0.5 µm,
  W ≈ 56 µm). **Tasks 6/9:** output currents reach ~1.9× nominal at the
  fast cross corners at 125 °C (power, headroom, compliance) and ~0.6× at
  the slow ones at −40 °C (slew). The NMOS sink outputs hold their current
  down to ~0.3 V at the output node (76 µA of 80 at 0.2 V).
- Total supply current is about 0.77 mA without the probe (OTA1 ~374
  incl. its 80 µA bias diode, OTA2 ~94, inbuf 100, ladder 100, bias
  branches ~60, clock generator ~30 µA; Task 6 R12: 120 µA tail), about
  2.5 mW.

**Cost if wrong:** a startup failure leaves the whole on-chip loop dead
at that corner. The external-loop fallback (`ui[4]`) still makes a
working pedal. A spread above 30 % at the slow end is what
`test_settle_half_bias` already covers (−50 %).

### (f) Area allocation (≤ 85,000 µm²)

The space beside the digital is 231,396 − 137,253 = 94,143 µm², a strip
about 256 µm wide by the full tile height, or an L shape. The allocation
is a **ceiling per block** (`<block>.area_um2_max`). Layout tests (Tasks
11-13) assert it. The estimate is the best guess today.

| block | estimate µm² | allocation µm² | basis |
|---|---|---|---|
| `loop` MOM signal caps, both sides, int1 + int2 | 18,400 | 21,000 | 7.09 pF at 0.5 fF/µm² × 1.3 (first study MOM model). Task 10 drew and extracted the arrays: 16,700 µm² with routing and dummies |
| `ota1` (FD folded cascode, long-L sources, guard ring) | 4,500 | 6,000 | prior-art OTA1 sizes at ~2× its current |
| `ota2` (scale 0.25) | 1,500 | 2,000 | |
| `cmfb` (2 × SC CMFB: 0.75 pF MOM + switches) | 2,000 | 2,500 | Cc 200 / Cs 100 fF per side for OTA1, ×0.25 for OTA2 |
| `comparator` | 800 | 1,500 | StrongARM + inverters + NOR latch |
| `switches` (~40 TGs + DAC select logic) | 2,000 | 3,000 | |
| `clockgen` (std cells) | 2,000 | 2,500 | ~40 cells incl. delay chains |
| `bias` | 2,000 | 3,000 | beta multiplier + mirrors + startup |
| `refs` (ladder + 20 pF MOS decap + VCM divider + 2 × 500 Ω) | 8,000 | 8,500 | 54 × 100 µm² MOS-cap units at the GF180 rule pitch (1.29× incl. ring), Task 5 |
| `inbuf` | 6,000 | 7,000 | low-1/f input pair (large W·L), two stages |
| `probebuf` | 2,000 | 2,500 | class-A, 300 µA into 10 kΩ |
| `decap` (analog VDPWR-VGND, 20 pF) | 5,000 | 5,000 | local supply decoupling next to the loop |
| `routing` (guard rings, channels, pin straps) | 10,000 | 12,000 | ~15 % of the blocks |
| **total** | **64,200** | **76,500** | budget 85,000; 8,500 unallocated |

- Spare against the 85k budget: **27 % on the estimate** and 12 % on the
  allocation. The Step 6 "≥ 30 %" is met only on the study model (see
  Status). The study's own (single-ended, shared-cap) area model gives
  33.3k µm² for the recommended point, 61 % spare (`docs/study.md`). The
  gap is the FD caps, the decap, the probe buffer and the guard rings,
  which that model never priced.
- MOM density (Task 10, Magic extraction, not silicon): 0.789 fF/µm² for
  the bare 125 fF unit, 0.414 fF/µm² for the routed int1 array. The loop's
  arrays take 16.7k of the 21k (`analog/results/momcap.txt`).

**Cost if wrong:** if a block overruns its allocation, the 10k
unallocated reserve absorbs it first, and the 9.1k between the 85k budget
and the 94.1k of free space is the last resort (it would squeeze the
digital's routing margin). Moving Cs to 750 fF (+9k) or doubling OTA1
(+~4k) both fit inside the reserve, but not both together.

## Key specs at a glance (`analog/specs.yaml`)

| block | headline limits |
|---|---|
| loop | fs 6.144 MHz; Cs/Ci/Cdac 500/2000/375 fF; Cs2/Ci2/Cdac2 125/500/46.9 fF; VREFP/VCM/VREFN 2.85/1.65/0.45 V; FS 1.8 V pk diff; SNDR ≥ 84 typ, ≥ 80 corners |
| ota1 | ≥ 60 dB over ±0.8 V/side; GBW ≥ 55 MHz at 1.3 pF; PM ≥ 60°; SR ≥ 30 V/µs per output (I_tail/2/CL); 0.1 % in ≤ 62 ns (R23; and in ≤ 66.9 ns at −45 % bias, R21/R28); ≤ 11 µV rms in band (R11); tail 120 µA (1.5 × ibn_ota1) |
| ota2 | scale 0.25 (20 µA tail); ≥ 50 dB; GBW ≥ 30 MHz at 0.3 pF; 1 % in ≤ 62 ns (R23) |
| cmfb | 200 mV CM step: monotonic (≤ 5 % overshoot), 1 % in ≤ 3 µs; CM within ±20 mV |
| comparator | ±100 µV in ≤ 5 ns; hysteresis ≤ 1 mV; offset ≤ 20 mV |
| switches | Ron·C ≤ 1.5 ns over 0.3-3.0 V |
| clockgen | non-overlap ≥ 1.5 ns strict, ≤ 6 ns at 50 %; advance ≥ 0.6 ns strict, ≤ 4 ns at 50 %; φ2 window ≥ 71 ns at every PVT point (R16); q setup ≥ 10 ns, hold ≥ 5 ns; adc_fb leads φ2 by ≥ 1 ns |
| bias | 10 µA core; spread ≤ 30 %; startup ≤ 50 µs |
| refs | taps within 15 mV; bit-pattern-dependent error ≤ 0.5 LSB; 100 µA; 10 + 10 pF decap; VCM 500 Ω to ua[2], ≥ 1 µF mandatory; VCM noise ≤ 3 µV, VDPWR→VCM ≥ 30 dB at 1 kHz |
| inbuf | gain 1 (gain 2 / FR-13 deferred, R26); native-NMOS input + steered PMOS pair, 0.3-2.7 V input range; THD ≤ −80 dB at ±1.2 V, ≤ −90 dB at ±0.6 V; ≤ 12 µV rms; leakage ≤ 1 nA at 125 °C; 0.1 % Cs-kick settling in 66.9 ns (R21 window, R28) |
| probebuf | 5 pF + 10 kΩ load; ≥ 1 MHz; 0.8-2.4 V; input load 20 fF on / 5 fF off |

`refs.recovery_lsb_max` (ruling R2): Plan Task 5's `test_refs_recovery`
asserts that the **bit-pattern-dependent part of the reference error ≤
`refs.recovery_lsb_max`** (0.5 LSB = FS/65,536 = 27 µV). The measured
quantity is VREFP − VREFN at the sampling edge after a +1 bit versus
after a −1 bit. With separate Cdac, a constant per-cycle droop is only a
gain error and is not counted.

## Open risks handed on

- The input buffer's ±1.2 V input range at VDD 3.0 V (d) is the hardest
  block. The planned native-NMOS pair needs Task 4 data on
  `nfet_06v0_nvt`. Watch it first in Task 9.
- The external VCM cap on `ua[2]` is part of the noise budget (c). Put
  it in the board BOM and the docs/info.md pin notes (Plan 3).
- OTA1 noise. The Task 3 spec was 6 µV rms in band, which the prior art
  reached (5.5–6.5 µV) with a large NMOS pair. Task 6 measured
  7.7–10.2 µV with a PMOS pair whose area is capped by its input-cap
  allowance, and R11 set the spec to 11 µV, about 84 dB all-in. Chopping,
  or a larger pair with a larger `loop.cp_ff`, are the levers if Task 8
  falls short.
  **OTA1 is chopped since 2026-12-27.** The numbers above use the PDK's
  average flicker noise. With its worst case (`fnoicor` = 1) OTA1 would have
  about 30 µV, and the ADC about 79 dB. Choppers at the input pair, the
  folding nodes and the top current sources now move OTA1's flicker noise
  and offset to `mod_clk` / 2 = 3.072 MHz (`ota.py`, `chopgen` in
  `clockgen.py`). In-band noise of OTA1 falls to about 1.6 µV in the
  worst case. `ota1.txt` lists the noise with the choppers parked, so
  without this gain.
- TT supply noise in band (c) is unknown. Ratiometric references make it
  a gain modulation.
- `loop.cp_ff` (200 fF, assumed; 225 fF since OTA1 has choppers, whose
  switches add 25 fF) is too low. The Ci array alone puts about
  182 fF on each OTA1 summing node (84 fF to substrate, the rest to
  neighbours), against the 80 fF left after the OTA's own 120 fF. With
  about 302 fF the hand estimate is: feedback factor 0.650 → 0.630 (about
  3 % slower settling) and typical all-in SNDR 85.1 → about 84.7 dB
  (limit 84). `cp_ff` stayed at 200 until the Task 8 campaign was done,
  because it is in the loop deck and a change would orphan the cached
  runs. Task 11 must re-check settling and noise with the extracted value,
  or lower the parasitic (Ci shape, shielding).
  Task 11 result: with the extracted OTA1 plus the 182 fF, settling at ss
  125 °C is 41.0 ns (limit 62) and 65.7 ns at the low bias limit (limit
  67.8), so the Ci shape can stay. Noise is still the hand estimate until
  the loop is re-run with the extracted value.
