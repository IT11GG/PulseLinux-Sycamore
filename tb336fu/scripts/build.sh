#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail
cd "$(dirname "$0")/.."
export W=${W:-/var/tmp/pulse-tb336fu-2a} RADIO=${RADIO:-1} JOBS=${JOBS:-7}
test -d "$W/kernel"
exec 8>"$W/build.lock"
flock 8
log=$(mktemp -d "$W/run.XXXXXXXX")
echo "Logs: $log"
run() {
    local name=$1
    shift
    "$@" 2>&1 | tee "$log/$name.log"
}
run integrate bash scripts/integrate.sh
run host bash scripts/host.sh
run memory python3 tests/memory.py
run power python3 tests/power_graph.py
run thermal python3 tests/thermal.py
run firmware python3 scripts/himax.py --test
run min bash scripts/kernel.sh tb336fu_minimal configure Image
run dev bash scripts/kernel.sh tb336fu_development configure Image modules
run dt bash scripts/dt.sh
run ext bash scripts/external.sh
run sparse bash scripts/sparse.sh
run board python3 tests/board.py
run panel python3 -B tests/panel.py
run ram bash scripts/initramfs.sh
run virt bash scripts/kernel.sh virt configure Image
run qemu python3 tests/qemu.py
if [[ $RADIO == 1 ]]; then
    if [[ ! -d $W/radio ]]; then
        run radio-fetch bash ../connsys/fetch-base.sh "$W/radio"
    fi
    test "$(git -C "$W/radio" rev-parse HEAD^{tree})" = 09a806bc6e0ea3238a65837e88fbf3f9cac330e3
    export RADIO_DIR="$W/phase2c/clean"
    if [[ ! -d $RADIO_DIR ]]; then
        git clone -q "$W/radio" "$RADIO_DIR"
    fi
    test "$(git -C "$RADIO_DIR" rev-parse HEAD^{tree})" = 09a806bc6e0ea3238a65837e88fbf3f9cac330e3
    if git -C "$RADIO_DIR" diff --quiet HEAD; then
        git -C "$RADIO_DIR" apply "$PWD/hardware/connsys.patch"
    fi
    git -C "$RADIO_DIR" diff HEAD | cmp - hardware/connsys.patch
    run radio taskset -c "0-$((JOBS-1))" env BUILD="$W/tb336fu_development" bash "$RADIO_DIR/build.sh"
fi
run audit python3 tests/audit.py
if [[ ${GRAPHICS:-0} == 1 ]]; then run graphics bash graphics/test.sh; fi
