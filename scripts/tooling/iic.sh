#!/bin/bash
# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
# Run a command inside IIC-OSIC-TOOLS (ngspice, xschem, magic, klayout, netgen).
#   iic.sh ngspice -b foo.cir        batch simulation
#   iic.sh xschem / iic.sh klayout   GUI through WSLg (DISPLAY/WAYLAND passed through)
#   iic.sh --versions                print image digest + tool versions
# The repo and ~/.ciel are mounted at the same paths as on the host, the image's
# own entrypoint (VNC/X startup) is bypassed, and files are written as the host
# uid/gid. IIC_NAME=<n> names the container (so callers can docker kill it). PDK_ROOT is the ciel version below (NOT the image's bundled PDK).
set -eu

IMAGE_DIGEST="hpretl/iic-osic-tools@sha256:bc8a36ad88a3c9a8edf24cb4fa97141aaa570e1243be50b28eb90f980498e380"
PDK_VERSION="54435919abffb937387ec956209f9cf5fd2dfbee"
CIEL="${CIEL_HOME:-$HOME/.ciel}"
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
export PDK_ROOT="$CIEL/ciel/gf180mcu/versions/$PDK_VERSION"

[ -d "$PDK_ROOT/gf180mcuD" ] || { echo "iic.sh: PDK $PDK_ROOT/gf180mcuD not found (ciel fetch --pdk-family gf180mcu $PDK_VERSION)" >&2; exit 2; }
have=$(docker image inspect "$IMAGE_DIGEST" --format '{{.Id}}' 2>/dev/null || true)
want="sha256:${IMAGE_DIGEST##*sha256:}"
if [ "$have" != "$want" ]; then
  echo "iic.sh: image $IMAGE_DIGEST not present or digest differs (have '${have:-none}'); docker pull $IMAGE_DIGEST" >&2
  exit 2
fi

if [ "${1:-}" = "--versions" ]; then
  echo "image: $IMAGE_DIGEST"
  echo "pdk:   $PDK_VERSION"
  set -- bash -c 'ngspice -v | sed -n 2p; echo "magic $(magic --version)"; klayout -v; xschem -v 2>&1 | grep -m1 XSCHEM; netgen -batch quit </dev/null 2>&1 | grep -m1 Netgen'
fi
[ $# -gt 0 ] || { echo "usage: iic.sh <cmd...> | --versions" >&2; exit 2; }

args=(--rm -i ${IIC_NAME:+--name "$IIC_NAME"} -u "$(id -u):$(id -g)" --entrypoint env
      -e HOME=/tmp -e PDK_ROOT -e PDK=gf180mcuD -e PDKPATH="$PDK_ROOT/gf180mcuD"
      -e PATH="/foss/tools/bin:/foss/tools/klayout:/usr/local/bin:/usr/bin:/bin"
      -v "$REPO:$REPO" -v "$CIEL:$CIEL:ro" -v /tmp:/tmp -w "$PWD")
[ -t 0 ] && args+=(-t)
# WSLg / X11 display passthrough (only matters for GUI tools)
[ -n "${DISPLAY:-}" ] && args+=(-e DISPLAY)
if [ -n "${WAYLAND_DISPLAY:-}" ]; then args+=(-e WAYLAND_DISPLAY -e XDG_RUNTIME_DIR=/mnt/wslg/runtime-dir); fi
[ -d /tmp/.X11-unix ] && args+=(-v /tmp/.X11-unix:/tmp/.X11-unix)
[ -d /mnt/wslg ] && args+=(-v /mnt/wslg:/mnt/wslg)
exec docker run "${args[@]}" "$IMAGE_DIGEST" "$@"
