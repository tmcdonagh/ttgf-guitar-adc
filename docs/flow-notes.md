# Flow notes: mixed-signal build on TT gf180mcuD (analog template)

Date: 2026-11-28 (Task 1, mixed-signal go/no-go). Machine: WSL2 Linux, docker.

**Result: GO.** A LibreLane-hardened digital macro placed inside the TT GF
analog 2x2 DEF, wired to `ua[0]` with hand-drawn metal (Magic), passes the
full TT precheck locally (all 12 gf180mcuD checks), and top-level LVS is
clean (Magic extraction + netgen). Negative controls confirm both checks can
fail (see "Negative controls").

Not yet proven: the GitHub Actions run (nothing pushed). The local precheck
mirrors the `precheck` job of `TinyTapeout/tt-gds-action@ttgf26c` except
that KLayout/Magic come from docker instead of Nix.

## Tool inventory

| piece | version / location |
|---|---|
| Template | TinyTapeout/ttgf-analog-template (repo base 4c31725); workflows use `TinyTapeout/tt-gds-action/*@ttgf26c` (df73a1e) |
| tt-support-tools | `~/tools/ttgf/tt-support-tools`, main @ 21568ef (separate clone from the sky130 one in `~/tools/tt`, which stays at 7d2d2ef) |
| tt-gds-action | `~/tools/ttgf/tt-gds-action` @ ttgf26c (df73a1e), read for versions only |
| LibreLane | 3.0.14 (venv `~/tools/venv-ll`, Python 3.11.18); tt-gds-action pins 3.0.14 for gf180mcuD |
| LibreLane image | `ghcr.io/librelane/librelane:3.0.14` sha256:f91b21d75f79871f9ccf37451020b5d2f7b3236881a997ff709c561e8280a30f (Magic 8.3.623, Netgen 1.5.316, Yosys 0.62, OpenROAD dcf36133, KLayout 0.30.7) |
| KLayout for precheck | 0.30.12, TinyTapeout's Ubuntu 24.04 deb (the one tt-gds-action installs), in local image `tt-klayout:0.30.12` built from `scripts/tooling/klayout.Dockerfile` |
| precheck wrappers | `scripts/tooling/bin-precheck/{magic,klayout}` (docker, `$HOME` and `/tmp` mounted 1:1) |
| ciel | 2.6.1 (in venv-ll) |
| Docker | 29.1.3 |
| Project venv | `.venv` (system Python 3.14.4): numpy 2.5.5, scipy 1.18.1, pytest 8.4.2, cocotb 2.1.0 |

### PDK versions (ciel store `~/.ciel/ciel/gf180mcu/versions/`)

- `54435919abffb937387ec956209f9cf5fd2dfbee`: the gf180mcu version LibreLane
  3.0.14 pins (`librelane/pdk_hashes.yaml`). Used for the macro harden, i.e.
  the same PDK TT's own digital harden would use.
- `e8daeda73ca8f5814dbc0b11d1d05802251a3750`: pinned by
  `tt-gds-action/precheck/action.yml` for gf180mcuD. Used for top-level
  assembly (Magic), LVS and precheck.

Fetch: `source ~/tools/venv-ll/bin/activate && ciel fetch --pdk-family gf180mcu <hash>`.

## Setup from scratch

Everything outside the repo is created by `scripts/tooling/setup_tools.sh`
(idempotent, ~10 GB of downloads). Needs docker (user in the `docker` group),
git, and `python3.11` or `uv`. It does, in order:

```
# 1. LibreLane venv (Python 3.11; LibreLane 3.0.14 supports 3.10-3.12)
python3.11 -m venv ~/tools/venv-ll        # or: uv venv --seed --python 3.11 ~/tools/venv-ll
# 2. TT repos
git clone https://github.com/TinyTapeout/tt-support-tools.git ~/tools/ttgf/tt-support-tools
git -C ~/tools/ttgf/tt-support-tools checkout main          # tested at 21568ef (TT_TOOLS_REF=21568ef to pin)
git clone https://github.com/TinyTapeout/tt-gds-action.git ~/tools/ttgf/tt-gds-action
git -C ~/tools/ttgf/tt-gds-action checkout ttgf26c          # df73a1e; reference only
# 3. Python packages, three separate installs (tt-support-tools pins klayout==0.29.12,
#    precheck needs klayout>=0.30.8, so the precheck pins go last and win)
~/tools/venv-ll/bin/python -m pip install librelane==3.0.14          # brings ciel 2.6.1
~/tools/venv-ll/bin/python -m pip install -r ~/tools/ttgf/tt-support-tools/requirements.txt
~/tools/venv-ll/bin/python -m pip install -r ~/tools/ttgf/tt-support-tools/precheck/requirements.txt
#    tested result: klayout 0.30.14 (python module), gdstk 0.9.52,
#    yowasp-yosys 0.63.0.0.post1107, PyYAML 6.0.2, chevron 0.14.0
# 4. PDKs (both hashes)
~/tools/venv-ll/bin/ciel fetch --pdk-family gf180mcu 54435919abffb937387ec956209f9cf5fd2dfbee   # harden
~/tools/venv-ll/bin/ciel fetch --pdk-family gf180mcu e8daeda73ca8f5814dbc0b11d1d05802251a3750   # assembly/LVS/precheck
# 5. docker images
docker pull ghcr.io/librelane/librelane:3.0.14
docker build -t tt-klayout:0.30.12 -f scripts/tooling/klayout.Dockerfile scripts/tooling
```

In-repo tooling (`scripts/tooling/`):

- `setup_tools.sh`: the steps above.
- `klayout.Dockerfile`: Ubuntu 24.04 + TinyTapeout's `klayout_0.30.12-1_ubuntu24.04_amd64.deb`.
- `bin-precheck/magic`, `bin-precheck/klayout`: docker wrappers (`$HOME`
  and `/tmp` mounted 1:1, so PDK_ROOT and the repo must be under `$HOME`).
  `precheck_local.sh` puts them first on PATH; `assemble_top.py` uses the magic one.
- `preflight.sh`: sourced by the scripts; missing venv / PDK / tt-support-tools /
  docker image / input file -> `preflight: ... not found` + a fix hint, exit 2.
  Overrides: `VENV`, `TOOLS`, `TTGF`, `HARDEN_PDK`, `PRECHECK_PDK`, `MAGIC`.

The project venv (`.venv`, models + cocotb) is separate: `python3 -m venv
.venv && .venv/bin/pip install -r model/requirements.txt`.

## Commands (from the repo root)

```
python3 -m venv .venv && .venv/bin/pip install -r model/requirements.txt
.venv/bin/python -c "import numpy, scipy, cocotb"        # exits 0

scripts/harden_macro.sh codec_core     # LibreLane, ~7 min -> macro/codec_core/out/
.venv/bin/python scripts/assemble_top.py   # ~30 s       -> gds/, lef/ (and mag/, ignored)
scripts/precheck_local.sh              # TT precheck, ~2 min -> tt_submission/precheck_results.md
scripts/lvs_top.sh                     # Magic extract + netgen, ~10 s -> lvs/lvs.rpt
```

### 1. Harden the macro (`scripts/harden_macro.sh`)

Runs, in `macro/codec_core/`:

```
python -m librelane --docker-no-tty --dockerized \
  --pdk-root ~/.ciel/ciel/gf180mcu/versions/54435919abffb937387ec956209f9cf5fd2dfbee \
  --manual-pdk --pdk gf180mcuD --run-tag harden --overwrite config.json
```

and copies `runs/harden/final/{gds,lef,pnl,spice}/codec_core.*` and
`metrics.json` to `macro/codec_core/out/` (committed: the top-level assembly
needs them, and they are small).

`macro/codec_core/config.json` essentials:

- the TT gf180mcuD 3.3 V settings copied from `tt-support-tools/tech.py`
  (`GF180MCUDTech.librelane_config`): 7-track `gf180mcu_fd_sc_mcu7t5v0`,
  `VDD_PIN_VOLTAGE` 3.3, the 3v30 / 3v00 / 3v60 libs and STA corners;
- `VDD_NETS ["VDPWR"]`, `GND_NETS ["VGND"]`: the macro's power pins carry the
  project rail names, so the top level just overlaps them;
- `PDN_MULTILAYER false`: Metal4 vertical straps only (no Metal5; Metal5 is a
  forbidden layer in TT gf180 projects), `PDN_VWIDTH 2`, `PDN_VSPACING 2`,
  `PDN_VOFFSET 5`, `PDN_VPITCH 20`;
- `RT_MAX_LAYER Metal3` (Metal4 above the macro stays free for top-level use);
- `IO_PIN_ORDER_CFG` (`pin_order.cfg`): signals for the tile's pins on the north edge,
  signals for the analog macro on the west edge;
- `DIODE_ON_PORTS "in"` (antenna safety for the long top-level input wires);
- `DIE_AREA [0 0 454.72 301.84]`, `CLOCK_PERIOD 40.69`;
- `DESIGN_REPAIR_*` and `LAYERS_RC`: buffer for wires about 1.3 x as resistive and capacitive
  as the placer assumes by default. This cut the slow edges; more margin than this does not route.

Result (2026-12-20, `out/metrics.json`): setup slack +10.9 ns at max ss 125 C 3.0 V, hold slack
>= +0.10 ns at all nine corners, 88 % utilization, 0 DRC, 0 LVS, 0 antenna errors. Left over:
59 pins with edges slower than the 3 ns limit (slow corner only; 196 before), 51 nets over the
fanout guideline, one pin over the capacitance limit. (LibreLane skips its KLayout DRC step on
gf180mcuD; the precheck runs the full KLayout deck.)

### 2. Assemble the top (`scripts/assemble_top.py`)

Draws the analog macro (`analog/layout/analog_top_layout.py`), places it at (0, 0) and
`codec_core` at (256.48, 14.0) um, and routes the signals between them and the tile's pins with
`analog/layout/router.py` on Metal2-4. All pin positions come from the macro LEF and the template
DEF, so a macro with moved pins still lines up. Then:

- Unused digital outputs are wired to VGND.
- Power ports are full-height Metal4 stripes (y 5-320.36): one VGND and one VDPWR stripe of the
  analog macro, and the digital macro's straps right of x = 365 um. The analog and the digital
  supply are not joined inside the tile; TT's Metal5 grid joins them.
- Magic only writes the LEF. The GDS has a fixed timestamp: the same input gives the same file.

### 3. Precheck (`scripts/precheck_local.sh`)

Builds `tt_submission/` like the custom_gds action (gds, lef, `src/project.v`
as `<top>.v`, `pdk.json`), then:

```
cd ~/tools/ttgf/tt-support-tools/precheck
PDK_ROOT=~/.ciel/ciel/gf180mcu/versions/e8daeda73ca8f5814dbc0b11d1d05802251a3750 PDK=gf180mcuD \
  PATH=<repo>/scripts/tooling/bin-precheck:$PATH \
  python precheck.py --gds <repo>/tt_submission/tt_um_tmcdonagh_guitar_adc.gds --tech gf180mcuD
```

(`venv-ll` provides gdstk / klayout python / yowasp-yosys / pyyaml.)
Result, 2026-12-20: all 13 checks pass, including the full KLayout DRC deck and the antenna
check. Magic's DRC (`scripts/drc_block.sh gds/<top>.gds <top>`) also reports 0.

### 4. Top-level LVS (`scripts/lvs_top.sh`)

TT precheck does **no LVS** on gf180mcuD, so this is our own check. Magic extracts the tile at
transistor level and netgen compares it with `src/project.v`, the digital macro's netlist and
`analog/blocks/analog_top.py`. MOM capacitors are black boxes (checked in their own tests).

- Magic joins equal labels, which would hide an open between supply stripes. The script therefore
  labels one VGND stripe only and gives the digital VDPWR its own name.
- netgen always ends with `Top level cell failed pin matching`, because the 19 grounded outputs
  are one net with VGND in the layout. The script accepts exactly those 19 and nothing else.

Negative controls (2026-12-20): two config pins swapped, and one unused output left unconnected.
Both give `LVS FAIL`. The first version of the script passed the swap, so rerun these controls
after any change to its pass rule.

## First push / CI checklist

When Thomas pushes plan-1 (or main), the template's workflows run
`gds` (custom_gds: copies `gds/`, `lef/`, `src/project.v`, renders a PNG),
`precheck` and `viewer`, plus `docs`. The CI checks out tt-support-tools
**`main` at run time** (not 21568ef) and uses Nix KLayout, so check:

1. `gds` job green and the `tt_submission` artifact contains
   `tt_um_tmcdonagh_guitar_adc.{gds,oas,lef,v}`; the PNG render step only warns on failure.
2. `precheck` job: the same 12 rows as the local table above, all passing. Compare
   the "Run precheck" log against `tt_submission/precheck_results.md` locally.
3. If CI fails and local passes: `git -C ~/tools/ttgf/tt-support-tools log 21568ef..origin/main -- precheck tech/gf180mcuD`
   for new checks / DEF changes, and the PDK hash in `tt-gds-action/precheck/action.yml`
   at `ttgf26c` (still e8daeda?). Update the local clone, re-run
   `scripts/precheck_local.sh`, then fix and record the delta here.
4. `docs` job: `tt_tool.py --check-docs` passes locally; the PDF step is untested here.
5. Never submit a GDS without a clean local harden + precheck of that exact tree.

## Gotchas

1. LibreLane CLI: `--docker-no-tty` must come **before** `--dockerized`
   (everything after `--dockerized` goes into the container); otherwise
   "the input device is not a TTY".
2. Small macros: the default core margins are large on gf180. With a
   40.32 x 39.2 die the core was only 26.9 x 7.8 um and detailed placement
   failed (`DPL-0036`). 67.2 x 62.72 works. Size codec_core from the area
   study, not from the cell area alone.
3. The gf180 precheck DRC deck needs KLayout >= 0.30.8; the LibreLane 3.0.14
   image has 0.30.7. Hence the separate `tt-klayout:0.30.12` image for the
   precheck `klayout` wrapper (CI uses Nix for this).
4. `analog_pins: 4` means precheck requires `ua[0]`..`ua[3]` each to touch
   metal (Metal4 in a 0.1-0.5 um ring around the pad, or Via3 on it) **and**
   to have a non-empty `pinout` description. Metal on a pin above `analog_pins` = fail too.
5. Power ports: Metal4, width >= 0.8 um, each port rectangle within 10 um of
   the bottom and top edges (we use y 5-320.36). Metal5 is forbidden.
6. The GF analog DEF names the power special net `VPWR`; TT accepts `VPWR`
   as an alias of `VDPWR`. We use `VDPWR` everywhere.
7. Pins need a rectangle on the Metal4 label layer (46/10) as well as the text. With the text
   alone Magic writes a 0.01 um pin into the LEF and the pin check fails.
8. The `Power pin check` and `Verilog syntax check` read `src/project.v`
   (the workflow's `verilog_path`): it must mention `VGND` and `VDPWR`, and
   it only has to parse (yosys `read_verilog`, no elaboration).
9. The precheck reports directory is shared inside the tt-support-tools
   clone; `precheck_local.sh` deletes the old results first and copies
   `results.md` to `tt_submission/precheck_results.md`.
10. The template's `.gitignore` does not ignore `gds/` or `lef/`, and the gds
    workflow reads `gds/<top>.gds` / `lef/<top>.lef`: layout lives in-repo.
11. A config pin that ends on one small gate needs an antenna diode, connected no higher than the
   metal layer that collects the charge (`XANT` in `analog_top.py`, joined on Metal3).
12. `tt_tool.py --check-docs` fails on the template's placeholder
    `docs/info.md`; it now has real (short) sections and passes.

## Hand-off to Plans 2/3

Things Plan 1 leaves for the analog (Plan 2) and top-level (Plan 3) work.

Analog-facing timing contract of `codec_core` (also in the
`src/codec_core.v` header; clk = MCLK, rising edges):

- `adc_bit_int` / `adc_bit_ext` are sampled on the clk edge half a clk before
  `mod_clk` falls (clk/4 divider 3 -> 0); `adc_fb` changes on that
  same edge, and with `cfg_dbg` = 1 so do `adc_fb_pin` / `adc_raw`. `mod_clk` changes on falling clk edges.
- `mod_clk` is held low in reset. Polarity: 1 = +full-scale feedback.
- The comparator inputs are deliberately unsynchronized: a 2-FF
  synchronizer adds 0.5 T of excess loop delay, breaks the bench loop
  (d = 0.36, docs/bench-fallback.md) and the SC phase plan.
- `uo[5]` = `mod_clk` is needed for FPGA decimation of `uo[3]` (FR-8, with `ui[2]` = 1); the
  real top must keep a `mod_clk` tap.
- The decimator rings (24 x 16 non-reset flops) rotate even at idle: a
  continuous substrate/supply aggressor next to the loop. Everything but four flops runs on `gclk`,
  which skips the clk cycle around each input sample (`codec_clkgate`; the harden config's
  `CODEC_ICG` selects the library's clock-gate cell).
- Plan 2 Task 2 (spec Revision 1): `codec_core` is ADC only. The DAC
  (`src/dac_dsm.v`, `model/dac_dsm.py`, its `test_dsp` tests) stays in the
  repo for the later DAC project but is not instantiated; `dac_sd` /
  `dac_bit` are gone, `uo[2]` is a spare tied 0. `ui[2]` (`cfg_dbg`) lets the modulator bit out on `uo[1]` and `uo[3]`.

Open rulings and decisions:

- R22(b): DONE 2026-11-29, 2x2 GO (docs/area.md "Trial harden"): codec_core routes in 180k um^2 (cliff ~165k), ~51k left for analog. Original note: trial-harden `codec_core` (CTS, buffers, real utilization) before
  committing to 2x2; the as-built 104.1k um^2 of cells leaves ~16 % digital
  margin at m = 4 and ~8 % at m = 8 before CTS/buffers (+5-15 %), and the
  m = 4 settling margin is thin (docs/area.md, docs/study.md).
- R23: NRZ vs QRZ feedback code for the bench loop (edge-asymmetry ISI,
  docs/bench-fallback.md) is a decision for Thomas.
- Sub-clk STA on the I2S pads: BCLK/LRCLK/DIN are oversampled by clk; the
  real top needs input/output delay constraints for the pads (SDOUT is
  launched on the detected BCLK rising edge (~3 clk after the pad edge,
  R15) for B7's next rising-edge sample; BCLK/LRCLK/DIN pass 2-FF
  synchronizers).

## Analog flow (Plan 2): ngspice / xschem / magic in IIC-OSIC-TOOLS

Added 2026-11-29. Analog simulation runs in the `hpretl/iic-osic-tools` image,
pinned by digest inside `scripts/tooling/iic.sh` (it refuses to run if the local
image differs). Pull once:
`docker pull hpretl/iic-osic-tools@sha256:bc8a36ad88a3c9a8edf24cb4fa97141aaa570e1243be50b28eb90f980498e380`.

| piece | version |
|---|---|
| image | `hpretl/iic-osic-tools@sha256:bc8a36ad88a3c9a8edf24cb4fa97141aaa570e1243be50b28eb90f980498e380` |
| ngspice | 47 (KLU) |
| magic | 8.3.706 |
| netgen | 1.5.332 |
| klayout | 0.30.14 |
| xschem | 3.4.8RC |
| PDK | host ciel `54435919abffb937387ec956209f9cf5fd2dfbee` (gf180mcuD), NOT the image's bundled PDK |

`scripts/tooling/iic.sh --versions` reprints this.

`scripts/tooling/iic.sh <cmd...>` bypasses the image's VNC entrypoint, runs as
the host uid/gid, mounts the repo and `~/.ciel` (read-only) at the same paths
and `/tmp`, and sets `PDK_ROOT` (the ciel version above) and `PDK=gf180mcuD`.

GUI (WSLg): `scripts/tooling/iic.sh xschem` or `scripts/tooling/iic.sh klayout`.
The wrapper forwards `DISPLAY`, `WAYLAND_DISPLAY` and mounts `/tmp/.X11-unix` and
`/mnt/wslg`. Not tested interactively in Task 1.

Python harness: `analog/sim/spice.py` (`run`, `sweep`, `CORNERS`). Netlist body
only; `run` adds `.param vdd`, `.temp`, the model libs and `.end`, runs
`ngspice -n -b -r` and parses the binary rawfile into numpy arrays. Tests:
`.venv/bin/pytest analog/ -q`. Smoke test: `python analog/sim/smoke_inv.py`
-> `analog/results/smoke_inv.txt`.

Model gotchas (gf180mcuD, ngspice-47):
- Load `design.ngspice` with `.include` (plain `.param`s, no section), then
  `.lib sm141064.ngspice <corner>` with corner in `typical ff ss fs sf`.
  Using `.lib` on design.ngspice gives "Undefined parameter" errors.
- Models are native BSIM4: no OSDI, no `.spiceinit` needed.
- Devices are subckts `nfet_03v3` / `pfet_03v3` (`d g s b`, params `w l nf m`),
  so instantiate with `X`.
- Raw simulation files stay in `/tmp` and are deleted; only text/png results
  under `analog/results/` are committed (`*.raw` is git-ignored).
- `netgen -batch quit` and `xschem -v` wait on stdin; give them `</dev/null`.

Smoke result (inverter, 27 C, 3.3 V): switching threshold 1.40-1.66 V and
tpHL 81 ps (ff) to 110 ps (ss) across the 5 corners.

## ADC-only codec_core at 24.576 MHz (Plan 2 Task 2, 2026-11-29)

`macro/codec_core/config.json`: `CLOCK_PERIOD` 40.69 (MCLK 24.576 MHz, the
silicon clk; the trial harden used 80 ns), region 454.72 x 301.84 um
(137,253 um^2, docs/area.md "ADC-only harden"), and
`EXTRA_EXCLUDED_CELLS ["gf180mcu_fd_sc_mcu7t5v0__dly*"]`.

Gotcha 13: without that exclusion the OpenROAD resizer (LibreLane 3.0.14,
gf180mcu 7-track) uses the `dlyb_1` delay cells as fanout / repair buffers
(95 of them in the first 40.69 ns run), each ~4-5 ns at ss 125C, so a
handful of them ate half the clock period. The PDK's LibreLane config does
not exclude the `dly*` cells; we do, for synthesis and PnR (hold repair
then uses ordinary buffers, hold still met at every corner).

Result at the design point: setup WNS +13.23 ns at `max_ss_125C_3v00`
(+14.23 nom_ss), worst typical path 13.5 ns (nom_tt slack 27.22), hold WS
+0.095 ns (all 9 corners met), DRC 0, LVS 0, antenna 0. Residual sign-off
items as in the trial (max-slew at ss, CTS leaf fanout, 1 max-cap on the
clock root) are left for Plan 3.

### Re-harden of 2026-12-27

Settings changed in `config.json`: four more STA corners (ff 125 C, ss -40 C),
repair margin 20 %, density 78 %, `SYNTH_STRATEGY` "AREA 2",
`GRT_ADJUSTMENT` 0.25 and `GRT_ALLOW_CONGESTION` (global routing reports an
overflow of 1; detailed routing resolves it with 0 DRC errors).
`codec_core.sdc` adds two things to LibreLane's constraints:

- `mod_clk` has an output delay of 11.5 ns, so that the analog sample is taken
  before the core's next clock edge at every corner.
- `clock_tree_synthesis` runs with `-no_insertion_delay`. Otherwise OpenROAD puts
  delay buffers in front of the few flops on the ungated clock, to match the
  latency of the gated clock. They nearly doubled the current in the quiet cycle
  and delayed `mod_clk`. `CTS_DELAY_BUFFER_DERATE_PCT`,
  `CTS_DISABLE_POST_PROCESSING` and `RSZ_DONT_TOUCH_RX` do not stop this.

Result, worst of the 13 corners: setup +1.18 ns (the strict `mod_clk` limit),
hold +0.105 ns; DRC, LVS and antenna 0. Left over: 37 slew violations, all at
ss 125 C, 1 max-cap and 50 fanout violations.

After every harden: `analog/sim/core_current.py` (the core's current for the
analog simulations) and the gate-level test
`cd test && make -B MODULE=test_chip GATES=1`.

### Re-harden of 2026-12-31

New input `cfg_dbg` (`ui[2]`) and new output `adc_fb_pin` (`uo[1]`); same settings. Worst of the 13
corners: setup +1.53 ns (`mod_clk` again), hold +0.108 ns; DRC, LVS and antenna 0. Left over: 58
slew violations, all at ss 125 C (worst 3.8 ns against 3 ns), 1 max-cap and 51 fanout violations.
The current pulse at the edge that samples the bit fell from 4.2 to 2.5 pC, because the two debug
outputs stand still.

FPGA image: docs/fpga.md.
