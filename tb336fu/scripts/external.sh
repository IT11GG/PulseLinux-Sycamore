#!/bin/bash
set -euo pipefail
source "$(dirname "$0")/workspace.sh"
private "$W"
cd "$(dirname "$0")/.."
W=${W:?private workspace required}
mkdir -p "$W/ext"
cp src/* "$W/ext/"
make -C "$W/kernel" ARCH=arm64 LLVM=1 O="$W/tb336fu_development" M="$W/ext" W=1 modules
cd "$W/ext"
python3 - <<'PY'
import shlex, subprocess, pathlib, plistlib
for base in ('sgm41513d_monitor','upm7610_guard'):
    line = pathlib.Path('.'+base+'.o.cmd').read_text().splitlines()[0]
    args = shlex.split(line.split(':=',1)[1])
    flags = [x for x in args[1:args.index('-c')] if not x.startswith('-Wp,-MMD')]
    out = base+'.plist'
    subprocess.run(['clang','--analyze',*flags,base+'.c','-o',out],check=True)
    with open(out,'rb') as f:
        assert not plistlib.load(f)['diagnostics']
    print('PASS: Clang ARM64 analysis', base)
PY
