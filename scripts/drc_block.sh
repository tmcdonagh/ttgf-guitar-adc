#!/usr/bin/env bash
# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
# DRC one layout cell: Magic drc(full), then the Tiny Tapeout precheck's KLayout deck
# (no density / antenna, as the precheck's main DRC step).
# Usage: scripts/drc_block.sh <gds> <cell>   exit 0 only if both report 0 errors, 1 on errors, 2 on tool failure
set -euo pipefail
[ $# -eq 2 ] || { echo "usage: $0 <gds> <cell>" >&2; exit 2; }
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
GDS="$(realpath "$1")"; CELL="$2"
PRECHECK_PDK="${PRECHECK_PDK:-e8daeda73ca8f5814dbc0b11d1d05802251a3750}"
DECK="$HOME/.ciel/ciel/gf180mcu/versions/$PRECHECK_PDK/gf180mcuD/libs.tech/klayout/tech/drc/gf180mcu.drc"
source "$REPO/scripts/tooling/preflight.sh"
need_file "$GDS" "layout" "generate it first"
need_file "$DECK" "precheck KLayout deck" "run scripts/tooling/setup_tools.sh"
need_docker tt-klayout:0.30.12
OUT="$REPO/build/drc/$CELL"; rm -rf "$OUT"; mkdir -p "$OUT"; cp "$GDS" "$OUT/in.gds"; cd "$OUT"
cat >magic.tcl <<TCL
crashbackups stop
gds read in.gds
if {[lsearch [cellname list allcells] $CELL] < 0} { puts "NO CELL $CELL"; quit -noprompt }
load $CELL
select top cell
expand
drc euclidean on
drc style drc(full)
drc check
set n 0
set f [open magic.rpt w]
foreach {why boxes} [drc listall why] {
  incr n [llength \$boxes]
  puts \$f "\$why: [llength \$boxes]: [lrange \$boxes 0 4]"
}
close \$f
set f [open magic.count w]; puts \$f \$n; close \$f
quit -noprompt
TCL
"$REPO/scripts/tooling/iic.sh" bash -c \
  'magic -dnull -noconsole -rcfile "$PDKPATH/libs.tech/magic/gf180mcuD.magicrc" magic.tcl' </dev/null >magic.log 2>&1 || true
[ -s magic.count ] || { echo "magic DRC did not run, see $OUT/magic.log" >&2; exit 2; }
m=$(cat magic.count)
echo "magic DRC: $m"; cat magic.rpt
"$REPO/scripts/tooling/bin-precheck/klayout" -b -r "$DECK" -rd input="$OUT/in.gds" -rd topcell="$CELL" \
  -rd variant=gf180mcuD -rd run_mode=deep -rd threads=1 -rd decks=all,-density,-antenna \
  -rd report="$OUT/klayout.xml" </dev/null >klayout.log 2>&1 || { echo "klayout DRC did not run, see $OUT/klayout.log" >&2; exit 2; }
[ -s klayout.xml ] || { echo "klayout DRC wrote no report, see $OUT/klayout.log" >&2; exit 2; }
k=$(grep -c '<item>' klayout.xml || true)
echo "klayout DRC: $k"; sed -n '/<items>/,$p' klayout.xml | { grep -oE '<category>[^<]*' || true; } | sort | uniq -c | head -20
[ "$m" = 0 ] && [ "$k" = 0 ]
