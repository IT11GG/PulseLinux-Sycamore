#!/bin/bash
set -euo pipefail
source "$(dirname "$0")/workspace.sh"
private "$W"
cd "$(dirname "$0")/.."
bash scripts/verify.sh built
bash scripts/fast.sh
python3 tests/board.py
python3 tests/panel.py
"$W/env/bin/python" tests/dt_inventory.py "$W/schema/arch/arm64/boot/dts/mediatek/mt6835-lenovo-tb336fu.dtb" "$LOG"
"$W/env/bin/python" tests/dt_negative.py
RADIO=0 python3 tests/audit.py
if [[ $RADIO == 1 ]]; then
    RADIO=1 python3 tests/audit.py
    python3 tests/radio.py
    python3 tests/radio_lifecycle.py
fi
python3 tests/qemu.py |tee "$LOG/qemu.log"
python3 scripts/results.py
(cd "$W"; sha256sum -c "$LOG/artifacts.sha256")
