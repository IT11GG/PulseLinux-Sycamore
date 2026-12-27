#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
[[ $EUID != 0 ]]
umask 077
export W=$(mktemp -d)
export PYTHONDONTWRITEBYTECODE=1
for file in scripts/*.sh graphics/*.sh initramfs/init; do bash -n "$file"; done
for patch in hardware/*.patch; do
    git -C "$W" apply --numstat <"$patch" | grep -E '^[0-9]+[[:space:]]+[0-9]+'
done
python3 - <<'PY'
from pathlib import Path
for p in Path('config').glob('*.config'):
    s=p.read_text().splitlines()
    for k in 'DEVMEM PROC_KCORE DEBUG_FS DEVTMPFS_MOUNT MODULE_UNLOAD'.split():
        if '# CONFIG_'+k+' is not set' not in s or any(x.startswith('CONFIG_'+k+'=') for x in s):
            raise ValueError((p,k))
    for k in 'STACKPROTECTOR_STRONG HARDENED_USERCOPY_DEFAULT_ON FORTIFY_SOURCE STRICT_KERNEL_RWX'.split():
        if 'CONFIG_'+k+'=y' not in s: raise ValueError((p,k))
PY
python3 -m unittest discover -v -s tests -p 'test_*.py'
python3 qualification/scripts/test_layout.py -v
for name in memory thermal power_graph; do python3 "tests/$name.py"; done
python3 scripts/himax.py --test
python3 tests/audit_inputs.py .
bash scripts/host.sh
