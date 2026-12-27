#!/bin/bash
set -euo pipefail
source "$(dirname "$0")/workspace.sh"
private "$W"
cd "$(dirname "$0")/.."
W=${W:?private workspace required}
gcc -Isrc -std=c11 -Wall -Wextra -Werror -fsanitize=undefined -fno-sanitize-recover=all tests/host.c -o "$W/host-test"
"$W/host-test"
clang --analyze -Isrc tests/host.c -o "$W/host.plist"
python3 - "$W/host.plist" <<'PY'
import plistlib,sys
with open(sys.argv[1],'rb') as f:
    assert not plistlib.load(f)['diagnostics']
print("PASS: Clang static analyzer (host logic)")
PY
