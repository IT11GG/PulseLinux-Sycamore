#!/bin/bash
set -euo pipefail
source "$(dirname "$0")/workspace.sh"
private "$W"
cd "$(dirname "$0")/.."
run() {
    local name=$1
    shift
    echo "$(date -u +%FT%TZ) $name"
    { time "$@"; } >"$LOG/$name.log" 2>&1 || { tail -30 "$LOG/$name.log"; return 1; }
}
run dev bash scripts/kernel.sh tb336fu_development configure Image modules
run ext bash scripts/external.sh
run sparse bash scripts/sparse.sh
if [[ $RADIO == 1 ]]; then
    run radio taskset -c "0-$((JOBS-1))" env BUILD="$W/tb336fu_development" bash "$W/phase2c/clean/build.sh"
fi
run min bash scripts/kernel.sh tb336fu_minimal configure Image
run virt bash scripts/kernel.sh virt configure Image
run ram bash scripts/initramfs.sh
run dt bash scripts/dt.sh
