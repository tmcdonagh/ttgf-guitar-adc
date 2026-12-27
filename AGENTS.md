# ttgf-guitar-adc

(Renamed from `ttgf-codec` 2026-12-19; the archive folder, and for now the local checkout, keep the old name.)

GF180 mono guitar ADC with I2S output for Tiny Tapeout (gf180mcuD, TT GF **analog** project,
2x2): a LibreLane-hardened digital macro (I2S slave,
decimator, config; ADC only since Plan 2 Task 2, the DAC modulator
src/dac_dsm.v is kept for a later project) next to hand-drawn analog (delta-sigma loop
amplifiers, input buffer), all in one analog project built from
TinyTapeout/ttgf-analog-template. Replaces the ADC side of the B7 pedal's
external codec, and its input preamp (B7 = `/home/tom/dev/tt26d-guitar-pedal`).
Top module `tt_um_tmcdonagh_guitar_adc`; digital macro `codec_core`, analog macro `adc_analog`.

## Archive

Documents live in `/home/tom/dev/ai-dev-archive/projects/ttgf-codec/`,
not in this repo.

- Specs: `specs/<feature-slug>/spec.md` (current: `specs/mono-codec/spec.md`)
  — read the relevant spec before changing design.
- Handoffs: `handoffs/` — **read the newest handoff at session start, before
  doing anything else.**
- Decisions: `decisions/` — check before revisiting a settled question.
- End every work session with `/handoff`.

## Build & test

Full commands, tool versions and gotchas: `docs/flow-notes.md`.

- One-time toolchain setup (venv-ll, TT repos, PDKs, docker images): `scripts/tooling/setup_tools.sh`

- Python venv (models, cocotb): `python3 -m venv .venv && .venv/bin/pip install -r model/requirements.txt`
- RTL tests (cocotb + Icarus, ~10 min for all four modules):
  `cd test && PATH=../.venv/bin:$PATH make -B` (one module:
  `make -B MODULE=test_i2s|test_dsp|test_top|test_chip`)
- Model / script / analog tests. Fast gate (seconds-minutes, skips the `slow` marker: full-PVT
  block grids and the Task 8 loop transients): `.venv/bin/pytest model/ scripts/ analog/ -m "not slow" -q`.
  Full (all, incl. `slow`; many hours, the loop runs are cached in `.cache/loop/`):
  `.venv/bin/pytest model/ scripts/ analog/ -q`. Marker registered in `pytest.ini`.
- Task 8 loop campaign (`analog/sim/loop_campaign.py`, log `.cache/loop/campaign.log`) runs four
  simulations at a time with one thread each (4 busy threads; 8 threads per run are hardly faster).
  While its pid (`.cache/loop/campaign.pid`) is alive run at most ONE other simulation job (2 threads):
  6 of the PC's 16 threads in total. Pause it without losing work with
  `docker pause $(docker ps -qf name=ttgf-spice)`, resume with `docker unpause` the same way.
  Start or resume it as a user service, so it outlives the shell (a `nohup` start from an agent shell died):
  `systemd-run --user --unit=adc-loop-campaign --working-directory="$PWD" --setenv=PATH="$PATH" "$PWD/.venv/bin/python" analog/sim/loop_campaign.py`;
  finished runs are skipped.
- Hard dependency: a sibling checkout of the B7 pedal at
  `../tt26d-guitar-pedal` (tested with B7 1d9c5b8). `test/Makefile` compiles B7's RTL
  for the I2S co-simulation (`test_i2s`) and `test/vectors.py` reads B7's
  `test/audio_in.wav` (the riff used by `test_dsp`); the Makefile stops with
  a clear message if it is missing.
- Digital area on GF180 cells: `scripts/area_gf.sh codec_core src/codec_core.v src/i2s_slave.v src/decim.v src/mult.v` (docs/area.md)
- ADC study (regenerates docs/study.md): `.venv/bin/python -m model.study`
- Analog specs: `analog/specs.yaml` (every block-test limit; `analog/specs.py::load()`), reasoning in `docs/analog-arch.md`; reference-loading model: `.venv/bin/python -m model.ref_loading`
- FPGA build (iCE40 UP5K, digital stub `src/fpga_stub.v`): `fpga/build.sh` (docs/fpga.md)
- Harden the digital macro: `scripts/harden_macro.sh codec_core` (LibreLane 3.0.14, docker). Then rerun `.venv/bin/python analog/sim/core_current.py` (the core's supply current for `top_loop.py`) and the gate-level test `cd test && make -B MODULE=test_chip GATES=1`
- Assemble the top layout (gdstk + router, Magic for the LEF): `.venv/bin/python scripts/assemble_top.py` -> `gds/`, `lef/`
- Precheck (TT, local, no Nix): `scripts/precheck_local.sh`
- Top-level LVS (Magic + netgen): `scripts/lvs_top.sh`
- Block layout checks: `scripts/drc_block.sh <gds> <cell>`, `scripts/lvs_block.sh <gds> <cell> <spice>`, `scripts/pex_block.sh <gds> <cell>` (exit 0 = clean); MOM caps: `.venv/bin/python analog/layout/momcap.py` (writes `analog/results/momcap.txt`, GDS in `build/layout/`); OTA / CMFB: `analog/layout/{ota,cmfb}_layout.py` on the `lay.py` row + router toolkit, results `.venv/bin/python analog/layout/test_ota_layout.py`
- Analog macro: wiring in `analog/blocks/analog_top.py::instances()` (the only place), block positions in `analog/layout/floorplan.py::PLACE`, supplies and routing in `analog/layout/analog_top_layout.py` (maze router `analog/layout/router.py` + `router.cpp`, needs g++)
- Loop simulation of the whole analog macro with its drawn wiring: `.venv/bin/python analog/sim/top_loop.py` (many hours, cached in `.cache/loop/`, writes `analog/results/top_loop.txt`)
- Schematics: `.venv/bin/python analog/xschem/make_schematics.py` redraws `analog/xschem/*.sch`, `*.sym` and `png/` from the blocks' `netlist()` (run it after any size change; `analog/xschem/test_schematics.py` fails until you do; never hand-edit them)
- Analog toolchain (ngspice/xschem/magic/klayout in IIC-OSIC-TOOLS, digest-pinned): `scripts/tooling/iic.sh <cmd>`; versions `iic.sh --versions`; GUI `iic.sh xschem` / `iic.sh klayout`
- Analog sim harness tests (`analog/sim/spice.py`): `.venv/bin/pytest analog/ -q` (add `-m "not slow"` for the fast gate); smoke `python analog/sim/smoke_inv.py`
- Clean: `rm -rf macro/*/runs tt_submission lvs mag`

## Conventions

- Layout deliverables live in-repo (the template's gds workflow reads
  `gds/<top>.gds`, `lef/<top>.lef` and `src/project.v`). Regenerate them with
  the scripts above; never hand-edit the GDS.
- `src/project.v` is the structural top (macro instance + wiring) used for
  LVS and the precheck power-pin / syntax checks; keep it in sync with
  `scripts/assemble_top.py`.
- Never run more than two heavy jobs (harden, nextpnr sweep) at once.
- Commits on the working branch only (prefix `task N:`); Thomas pushes.
