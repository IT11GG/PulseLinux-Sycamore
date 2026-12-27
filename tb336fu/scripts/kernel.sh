#!/bin/bash
set -euo pipefail
source "$(dirname "$0")/workspace.sh"
private "$W"
T=$(cd "$(dirname "$0")/.." && pwd)
W=${W:?private workspace required}
K="$W/kernel"
export ARCH=arm64 LLVM=1 KBUILD_BUILD_USER=pulse KBUILD_BUILD_HOST=offline KBUILD_BUILD_TIMESTAMP='2026-12-26 00:00:00 UTC'
export PATH="$W/env/bin:$PATH"
profile=$1
shift
case "$profile" in virt|tb336fu_minimal|tb336fu_development) ;; *) exit 2;; esac
O="$W/$profile"
mkdir -p "$O"
m=(make -C "$K" O="$O" -j"${JOBS:-12}")
if [[ ${1:-} == configure ]]; then
 "${m[@]}" KCONFIG_ALLCONFIG="$T/config/$profile.config" allnoconfig
 shift
fi
if (( $# )); then "${m[@]}" "$@"; fi
