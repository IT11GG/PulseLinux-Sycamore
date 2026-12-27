#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
source scripts/private.sh
case "$1" in
    --clean)
        export W=$(mktemp -d "$BASE/run.XXXXXXXX")
        mode=clean ;;
    --incremental)
        [[ $W == "$BASE/"* && $W != "$CACHE" ]]
        private "$W"
        mode=built ;;
    *) echo 'Expected --clean or --incremental' >&2; exit 2 ;;
esac
private "$W"
export LOG=$(mktemp -d "$W/logs.XXXXXXXX")
echo "W=$W LOG=$LOG"
date +%s >"$LOG/start"
if [[ $mode == clean ]]; then
    bash scripts/sources.sh 2>&1 | tee "$LOG/sources.log"
else
    python3 scripts/snapshot.py check
fi
bash scripts/verify.sh "$mode" | tee "$LOG/verify.log"
bash scripts/compile.sh | tee "$LOG/stages"
date +%s >"$LOG/end"
bash scripts/finish.sh 2>&1 | tee "$LOG/tests.log"
python3 scripts/snapshot.py record
