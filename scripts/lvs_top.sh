#!/usr/bin/env bash
# Top-level LVS: extract gds/<top>.gds with Magic (full transistor-level,
# hierarchical) and compare with netgen against the reference netlist
# src/project.v + the macro's powered netlist + the analog macro's netlist
# (analog/blocks/analog_top.py) + the stdcell SPICE. MOM capacitor units are black boxes, as in
# scripts/lvs_block.sh. Magic joins equal labels, which would hide an open between supply stripes.
# So this labels one VGND stripe only and gives the digital VDPWR stripes (a separate piece of metal
# inside the tile; TT's Metal5 grid joins it) their own name: an open shows up as an extra net.
# TT precheck has no LVS for gf180mcuD, so this is our own check.
# Usage: scripts/lvs_top.sh        -> lvs/ (extracted spice, netgen report)
# Env: GDS (layout to check, default gds/<top>.gds), OUT (default lvs/)
set -euo pipefail
PRECHECK_PDK="${PRECHECK_PDK:-e8daeda73ca8f5814dbc0b11d1d05802251a3750}"
IMG="${LL_IMAGE:-ghcr.io/librelane/librelane:3.0.14}"
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TOP="$(sed -nE 's/^[[:space:]]*top_module:[[:space:]]*"([^"]+)".*/\1/p' "$REPO/info.yaml")"
MACRO=codec_core
export PDK_ROOT="$HOME/.ciel/ciel/gf180mcu/versions/$PRECHECK_PDK" PDK=gf180mcuD
source "$REPO/scripts/tooling/preflight.sh"
need_dir "$PDK_ROOT/$PDK" "gf180mcu PDK $PRECHECK_PDK"
need_docker "$IMG"
SC="$PDK_ROOT/$PDK/libs.ref/gf180mcu_fd_sc_mcu7t5v0/spice/gf180mcu_fd_sc_mcu7t5v0.spice"
GDS="${GDS:-$REPO/gds/$TOP.gds}"
need_file "$GDS" "layout to check" "run .venv/bin/python scripts/assemble_top.py"
need_file "$REPO/macro/$MACRO/out/$MACRO.pnl.v" "macro netlist" "run scripts/harden_macro.sh $MACRO"
OUT="${OUT:-$REPO/lvs}"; rm -rf "$OUT"; mkdir -p "$OUT"
"$REPO/.venv/bin/python" -c "
import sys
sys.path.insert(0, '$REPO/analog/blocks')
import analog_top
open('$OUT/adc_analog.spice', 'w').write(analog_top.strip_std_cells(analog_top.netlist('lvs')))
import gdstk
lib = gdstk.read_gds('$GDS')
top = next(c for c in lib.cells if c.name == '$TOP')
labels = {n: sorted((l for l in top.labels if l.text == n), key=lambda l: l.origin[0]) for n in ('VGND', 'VDPWR')}
labels['VDPWR'][1].text = 'VDPWR_D'                # left to right: the analog stripe, then the digital ones
top.remove(*labels['VGND'][1:], *labels['VDPWR'][2:])
lib.write_gds('$OUT/layout.gds')
v = open('$REPO/src/project.v').read()
port, pin = '    input  wire       VDPWR,', '.VDPWR      (VDPWR)'
assert port in v and pin in v
open('$OUT/project.v', 'w').write(v.replace(port, port + ' input wire VDPWR_D,').replace(pin, '.VDPWR      (VDPWR_D)'))"
cat >"$OUT/extract.tcl" <<TCL
drc off
crashbackups stop
gds read $OUT/layout.gds
load $TOP -dereference
foreach c [cellname list allcells] {
  if {[string match momcap_u* \$c]} { load \$c -dereference; property LEFview true }
}
load $TOP -dereference
cd $OUT
extract do local
extract no capacitance
extract no coupling
extract no resistance
extract no adjust
extract all
ext2spice lvs
ext2spice blackbox on
ext2spice -o $OUT/$TOP.spice $TOP
quit -noprompt
TCL
cat >"$OUT/lvs.tcl" <<TCL
model blackbox on
set c1 [readnet spice $OUT/$TOP.spice]
set c2 [readnet spice $SC]
readnet spice $OUT/adc_analog.spice \$c2
readnet verilog $REPO/macro/$MACRO/out/$MACRO.pnl.v \$c2
readnet verilog $OUT/project.v \$c2
lvs "\$c1 $TOP" "\$c2 $TOP" $PDK_ROOT/$PDK/libs.tech/netgen/${PDK}_setup.tcl $OUT/lvs.rpt -json -blackbox
TCL
run() { docker run --rm -u "$(id -u):$(id -g)" -e HOME=/tmp -e PDK_ROOT -e PDK \
          -v /home/tom:/home/tom -v /tmp:/tmp -w "$OUT" "$IMG" "$@"; }
run magic -dnull -noconsole -rcfile "$PDK_ROOT/$PDK/libs.tech/magic/$PDK.magicrc" "$OUT/extract.tcl" >"$OUT/extract.log" 2>&1
run netgen -batch source "$OUT/lvs.tcl" >"$OUT/netgen.log" 2>&1 </dev/null
tail -n 4 "$OUT/netgen.log"
# the unused outputs are wired to VGND: netgen reports exactly those as pins the layout has merged
want="$(printf 'uo_out[%s]\n' 2 6 7; for b in uio_out uio_oe; do printf "$b[%s]\n" 0 1 2 3 4 5 6 7; done)"
got="$(sed -nE 's/^\(no pin, node is VGND\) *\|([^ ]+) *$/\1/p' "$OUT/lvs.rpt")"
if [ "$(sort <<<"$want")" = "$(sort <<<"$got")" ] && grep -q "^Netlists match uniquely with port errors\.$" "$OUT/lvs.rpt" \
   && [ "$(grep -cE "\(no (matching )?pin" "$OUT/lvs.rpt")" = "$(wc -l <<<"$want")" ] \
   && grep -q "^Device classes $TOP and $TOP are equivalent" "$OUT/lvs.rpt" \
   && ! grep -qE "\*\*|do not match|[Pp]roperty errors|\(no matching" "$OUT/lvs.rpt"; then
  echo "LVS PASS ($OUT/lvs.rpt)"; exit 0
fi
echo "LVS FAIL (see $OUT/lvs.rpt)"; exit 1
