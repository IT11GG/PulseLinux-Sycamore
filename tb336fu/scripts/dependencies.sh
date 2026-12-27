#!/bin/bash
set -euo pipefail
source "$(dirname "$0")/workspace.sh"
private "$CACHE"
if [[ $1 == install ]]; then private "$W"; fi
cd "$(dirname "$0")/.."
mode=$1
store="$CACHE/python"
mkdir -p "$store"
if [[ $mode == download ]]; then
    py=$(mktemp -d "$BASE/download.XXXXXXXX")
    python3 -m venv "$py"
    export PATH="$py/bin:$PATH"
    for lock in requirements-build.txt requirements.txt; do
        python -m pip download --no-cache-dir --no-deps --no-build-isolation --require-hashes -d "$store" -r "$lock"
        if [[ $lock == requirements-build.txt ]]; then
            python -m pip install --no-index --find-links="$store" --require-hashes -r "$lock"
        fi
    done
elif [[ $mode == install ]]; then
    [[ ! -e $W/env && ! -L $W/env ]]
    python3 -m venv "$W/env"
    export PATH="$W/env/bin:$PATH"
    for lock in requirements-build.txt requirements.txt; do
        python -m pip install --no-cache-dir --no-index --find-links="$store" --no-build-isolation --require-hashes -r "$lock"
    done
    python -m pip check
else
    exit 2
fi
