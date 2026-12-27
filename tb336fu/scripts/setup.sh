#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail
cd "$(dirname "$0")/.."
source scripts/private.sh
. /etc/os-release
[[ $ID == ubuntu && $VERSION_ID == 24.04 ]]
missing=()
for pkg in build-essential clang llvm lld gcc-aarch64-linux-gnu binutils-aarch64-linux-gnu device-tree-compiler qemu-system-arm python3-venv make git libssl-dev libelf-dev bc bison flex cpio zstd libyaml-dev swig python3-dev libgnutls28-dev libncurses-dev dwarves kmod rsync curl ca-certificates; do
    if ! dpkg-query -W -f='${Status}' "$pkg" 2>/dev/null | grep -q 'install ok installed'; then
        missing+=("$pkg")
    fi
done
if (( ${#missing[@]} )); then
    priv=()
    if (( EUID )); then priv=(sudo); fi
    "${priv[@]}" apt-get update
    "${priv[@]}" apt-get install -y --no-install-recommends "${missing[@]}"
fi
test -x "$CACHE/env/bin/pip" || python3 -m venv "$CACHE/env"
"$CACHE/env/bin/pip" install --no-cache-dir -r requirements.txt
"$CACHE/env/bin/pip" check
fetch() {
    local path="$CACHE/$1.git" url=$2 ref=$3
    if [[ ! -e $path ]]; then
        local dir
        dir=$(mktemp -d "$BASE/fetch.XXXXXXXX")
        git init -q --bare "$dir"
        git --git-dir="$dir" fetch --depth=1 "$url" "$ref"
        git --git-dir="$dir" update-ref refs/heads/pinned "$ref"
        git --git-dir="$dir" symbolic-ref HEAD refs/heads/pinned
        mv "$dir" "$path"
    fi
    test "$(git --git-dir="$path" rev-parse "$ref^{commit}")" = "$ref"
}
fetch kernel https://github.com/jimmielin/linux.git 42f8bad04d3e208a652621088b6f6c25a7588664
fetch sparse-src https://git.kernel.org/pub/scm/devel/sparse/sparse.git 56b9aef7e92602dceb11a8d9e4f17026405edb79
if [[ $RADIO == 1 && ! -d "$CACHE/radio.git" ]]; then
    ref=c749f3862e39650552e2017acd01fc159eaa6b31
    fetch donor https://github.com/jimmielin/xt2575-mainline-linux.git "$ref"
    dir=$(mktemp -d "$BASE/port.XXXXXXXX")
    test "$(git --git-dir="$CACHE/donor.git" rev-parse "$ref:connsys")" = 81dbae6591971d8576834a73aff731dbac30a3b3
    git --git-dir="$CACHE/donor.git" archive "$ref" connsys/fetch-base.sh connsys/patches | tar -x -C "$dir"
    bash "$dir/connsys/fetch-base.sh" "$dir/port"
    test "$(git -C "$dir/port" rev-parse HEAD^{tree})" = 09a806bc6e0ea3238a65837e88fbf3f9cac330e3
    git clone --bare --no-hardlinks "$dir/port" "$CACHE/radio.git"
fi
cd "$CACHE"
test -s bb.deb || curl -fL --retry 3 https://ports.ubuntu.com/pool/main/b/busybox/busybox-static_1.36.1-6ubuntu3.1_arm64.deb -o bb.deb
echo 'd96535e0402c011e0ee43449799df2f4504d44b842e4f2b3a6cbc845508eaafc  bb.deb' | sha256sum -c -
clang --version
ld.lld --version
aarch64-linux-gnu-gcc --version
dtc --version
qemu-system-aarch64 --version
python3 --version
git --version
