#!/bin/bash
set -euo pipefail
source "$(dirname "$0")/workspace.sh"
private "$W"
cd "$(dirname "$0")/.."
W=${W:?private workspace required}
cdroot="$PWD"
mkdir -p "$W/ram"
cd "$W/ram"
bb="$W/bb/usr/bin/busybox"
readelf -h "$bb" | grep AArch64
if readelf -l "$bb" | grep -q INTERP; then exit 1; fi
gcc -O2 "$W/kernel/scripts/gen_init_cpio.c" -o gen_init_cpio
cp "$cdroot/initramfs/init" init
cat >files <<END
dir /dev 0755 0 0
dir /proc 0555 0 0
dir /sys 0555 0 0
dir /bin 0755 0 0
nod /dev/console 0600 0 0 c 5 1
nod /dev/null 0666 0 0 c 1 3
nod /dev/zero 0666 0 0 c 1 5
file /bin/busybox $bb 0755 0 0
file /init init 0755 0 0
END
for tool in sh mount uname cat ls dmesg head tail tr sleep grep setsid; do
    echo "slink /bin/$tool busybox 0777 0 0" >>files
done
./gen_init_cpio -t 0 files | gzip -n -9 >initramfs.cpio.gz
gzip -dc initramfs.cpio.gz | cpio -it
sha256sum initramfs.cpio.gz
