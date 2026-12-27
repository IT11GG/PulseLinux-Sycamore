#!/bin/bash
set -euo pipefail
lock="$(cd "$(dirname "$0")" && pwd)/packages.sha256"
cd "$1"
[[ ! -L archives && -d archives ]]
diff -u <(cut -c67- "$lock" | LC_ALL=C sort) <(
    for file in *.deb archives/*.deb; do
        [[ ! -L $file && -f $file ]] || exit 1
        echo "$file"
    done | LC_ALL=C sort
)
sha256sum -c "$lock"
