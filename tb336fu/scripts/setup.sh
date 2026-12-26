#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail
cd "$(dirname "$0")/.."
export W=${W:-/var/tmp/pulse-tb336fu-2a}
mkdir -p "$W"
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
test -x "$W/env/bin/pip" || python3 -m venv "$W/env"
"$W/env/bin/pip" install -r requirements.txt
K="$W/kernel"
ref=42f8bad04d3e208a652621088b6f6c25a7588664
if [[ ! -e $K ]]; then
    git init -q "$K"
    git -C "$K" fetch --depth=1 https://github.com/jimmielin/linux.git "$ref"
    git -C "$K" checkout --detach FETCH_HEAD
fi
test "$(git -C "$K" rev-parse HEAD)" = "$ref"
cd "$W"
test -s bb.deb || curl -fL --retry 3 https://ports.ubuntu.com/pool/main/b/busybox/busybox-static_1.36.1-6ubuntu3.1_arm64.deb -o bb.deb
echo 'd96535e0402c011e0ee43449799df2f4504d44b842e4f2b3a6cbc845508eaafc  bb.deb' | sha256sum -c -
dpkg-deb -x bb.deb bb
clang --version
ld.lld --version
aarch64-linux-gnu-gcc --version
dtc --version
qemu-system-aarch64 --version
python3 --version
git --version
