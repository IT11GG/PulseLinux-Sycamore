#!/bin/bash
set -euo pipefail
G=${W:?private workspace required}/phase2c/graphics
mkdir -p "$G"/{lists/partial,archives/partial,root}
cd "$G"
if ! command -v qemu-aarch64-static >/dev/null; then
 if [[ ! -x host/usr/bin/qemu-aarch64-static ]]; then
 apt-get download qemu-user-static:amd64
 dpkg-deb -x qemu-user-static*amd64.deb host
 fi
fi
touch status
echo "deb [arch=arm64 signed-by=/usr/share/keyrings/ubuntu-archive-keyring.gpg] https://ports.ubuntu.com/ubuntu-ports noble main universe" >ports.list
opts=(-o APT::Architecture=arm64 -o APT::Architectures=arm64 -o Dir::Etc::sourcelist="$G/ports.list" -o Dir::Etc::sourceparts=- -o Dir::State::lists="$G/lists" -o Dir::State::status="$G/status" -o Dir::Cache::archives="$G/archives" -o Acquire::Languages=none -o Acquire::Retries=2)
apt-get "${opts[@]}" update
apt-get "${opts[@]}" -y --download-only --no-install-recommends install weston libegl-mesa0 libgl1-mesa-dri libgles2 libdrm2 libwayland-client0 libwayland-server0 libegl-dev libgles-dev mesa-utils-bin libc6-dev wayland-utils
for file in archives/*.deb; do dpkg-deb -x "$file" root; done
sha256sum archives/*.deb >manifest.sha256
