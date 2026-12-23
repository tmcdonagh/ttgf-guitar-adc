#!/usr/bin/env bash
# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
# LVS one layout cell: Magic hierarchical extraction, then netgen against a SPICE reference.
# MOM caps are metal, not devices: the unit cells (momcap_u*) are compared as black boxes, so
# this checks the wiring to them, and extraction (pex_block.sh) checks their inside.
# Two unconnected pieces of metal with the same label are an error: Magic would join them.
# Usage: scripts/lvs_block.sh <gds> <cell> <spice>   exit 0 only on "Circuits match uniquely", 1 on mismatch, 2 on tool failure
set -euo pipefail
[ $# -eq 3 ] || { echo "usage: $0 <gds> <cell> <spice>" >&2; exit 2; }
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
GDS="$(realpath "$1")"; CELL="$2"; REF="$(realpath "$3")"
OUT="$REPO/build/lvs/$CELL"; rm -rf "$OUT"; mkdir -p "$OUT"
cp "$GDS" "$OUT/in.gds"; cp "$REF" "$OUT/ref.spice"; cd "$OUT"
cat >extract.tcl <<TCL
drc off
crashbackups stop
gds read in.gds
load $CELL -dereference
foreach c [cellname list allcells] {
  if {[string match momcap_u* \$c]} { load \$c -dereference; property LEFview true }
}
load $CELL -dereference
extract do local
extract no all
extract warn all
extract all
ext2spice lvs
ext2spice blackbox on
ext2spice -o layout.spice $CELL
load $CELL
feedback save feedback.txt
quit -noprompt
TCL
cat >lvs.tcl <<TCL
model blackbox on
set a [readnet spice layout.spice]
set b [readnet spice ref.spice]
lvs "\$a $CELL" "\$b $CELL" \$env(PDKPATH)/libs.tech/netgen/gf180mcuD_setup.tcl lvs.rpt -blackbox
TCL
"$REPO/scripts/tooling/iic.sh" bash -c \
  'magic -dnull -noconsole -rcfile "$PDKPATH/libs.tech/magic/gf180mcuD.magicrc" extract.tcl >extract.log 2>&1
   netgen -batch source lvs.tcl >netgen.log 2>&1' </dev/null || true
[ -s layout.spice ] && [ -s lvs.rpt ] && grep -q "exttospice finished" extract.log || { echo "LVS did not run, see $OUT/*.log" >&2; exit 2; }
if [ -f feedback.txt ] && grep -h "more than one unconnected node" feedback.txt; then
  echo "LVS FAIL (open between equal labels, $OUT/feedback.txt)"; exit 1
fi
if grep -q "Final result: Circuits match uniquely" lvs.rpt && ! grep -qE "do not match|failed pin matching|Mismatch|[Pp]roperty errors" lvs.rpt; then
  echo "LVS PASS ($OUT/lvs.rpt)"; exit 0
fi
echo "LVS FAIL ($OUT/lvs.rpt)"; tail -n 40 lvs.rpt; exit 1
