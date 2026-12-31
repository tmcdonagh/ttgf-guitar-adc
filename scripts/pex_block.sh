#!/usr/bin/env bash
# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
# Parasitic extraction of one layout cell with Magic, flattened: every coupling and substrate
# capacitance, plus wire resistance unless PEX_R=0 (C only keeps the labelled net names whole).
# Usage: [PEX_R=0] scripts/pex_block.sh <gds> <cell>   prints the netlist path
# PEX_OUT: another work folder, for two extractions of one cell at a time
set -euo pipefail
[ $# -eq 2 ] || { echo "usage: [PEX_R=0] $0 <gds> <cell>" >&2; exit 2; }
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
GDS="$(realpath "$1")"; CELL="$2"; R="${PEX_R:-1}"
OUT="${PEX_OUT:-$REPO/build/pex/$CELL}"; rm -rf "$OUT"; mkdir -p "$OUT"; cp "$GDS" "$OUT/in.gds"; cd "$OUT"
if [ "$R" = 1 ]; then RX="extract do resistance"; RS="ext2spice extresist on"; else RX=""; RS=""; fi
cat >pex.tcl <<TCL
drc off
crashbackups stop
gds read in.gds
load $CELL
flatten ${CELL}_flat
load ${CELL}_flat
cellname delete $CELL
cellname rename ${CELL}_flat $CELL
select top cell
extract do local
$RX
extract all
ext2spice lvs
ext2spice cthresh 0
ext2spice rthresh 0
$RS
ext2spice -o pex.spice $CELL
quit -noprompt
TCL
"$REPO/scripts/tooling/iic.sh" bash -c \
  'magic -dnull -noconsole -rcfile "$PDKPATH/libs.tech/magic/gf180mcuD.magicrc" pex.tcl' </dev/null >pex.log 2>&1 || true
[ -s pex.spice ] || { echo "PEX failed, see $OUT/pex.log" >&2; exit 2; }
echo "$OUT/pex.spice"
