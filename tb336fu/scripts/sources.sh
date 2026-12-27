#!/bin/bash
set -euo pipefail
source "$(dirname "$0")/workspace.sh"
private "$W"
cd "$(dirname "$0")/.."
: "${W:?private new run directory required}" "${CACHE:?}"
[[ $EUID != 0 && -d $W && ! -L $W && $(stat -c %u:%a "$W") == "$EUID:700" ]]
clone() {
 local name=$1 dst=$2 hash=$3
 [[ ! -e $W/$dst && ! -L $W/$dst ]]
 git clone --no-hardlinks --no-checkout -q "$CACHE/$name.git" "$W/$dst"
 git -C "$W/$dst" checkout -q --detach "$hash"
 test "$(git -C "$W/$dst" rev-parse HEAD)" = "$hash"
 git -C "$W/$dst" fsck --no-dangling --no-reflogs --full
}
clone kernel kernel 42f8bad04d3e208a652621088b6f6c25a7588664
clone sparse-src phase2b/sparse-src 56b9aef7e92602dceb11a8d9e4f17026405edb79
if [[ ${RADIO:-1} == 1 ]]; then
 clone radio phase2c/clean "$(git --git-dir="$CACHE/radio.git" rev-parse HEAD)"
 r="$W/phase2c/clean"
 test "$(git -C "$r" rev-parse HEAD^{tree})" = 09a806bc6e0ea3238a65837e88fbf3f9cac330e3
 git -C "$r" apply --check "$PWD/hardware/connsys.patch"
 git -C "$r" apply "$PWD/hardware/connsys.patch"
fi
echo "d96535e0402c011e0ee43449799df2f4504d44b842e4f2b3a6cbc845508eaafc  $CACHE/bb.deb" | sha256sum -c -
dpkg-deb -x "$CACHE/bb.deb" "$W/bb"
bash scripts/dependencies.sh install
git -C "$W/kernel" apply --check "$PWD/hardware/display-touch.patch"
bash scripts/integrate.sh
