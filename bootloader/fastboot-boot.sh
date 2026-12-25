#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (c) 2026 Haipeng Lin <jimmie.lin@gmail.com>
#
# fastboot-boot.sh OUT: boot the kernel, initramfs and device tree of a
# mkimages.sh output directory once, through U-Boot's fastboot ("fastboot
# boot"), without installing or flashing anything. The next boot is the
# normal one again.
#
# U-Boot's fastboot only boots and answers getvar; it has no flash or erase.
# It is reached from the boot menu ("Fastboot (U-Boot)") or, when the tablet
# runs Linux, through U-Boot's one-shot flag: this script sets it over ssh
# and reboots. Host fastboot packs the kernel and initramfs into an Android
# boot image (header version 2, to carry the device tree); U-Boot ignores
# the load addresses in it.
#
# Environment:
#   T        ssh target (default root@10.42.0.94)
#   DTB      device tree (default OUT/mt6835-lenovo-sycamore.dtb, into which
#            U-Boot copies LK's per-boot data); "lk" boots with LK's device
#            tree instead
#   CMDLINE  kernel command line (default empty: LK's command line); a
#            non-empty one replaces LK's whole command line
#   ENTER    1 (default): reboot the tablet from Linux into U-Boot fastboot
#            first; 0: U-Boot fastboot is already waiting
#   WAIT     seconds to wait for U-Boot fastboot (default 120)
set -eu
OUT=$1
T=${T:-root@10.42.0.94}
DTB=${DTB:-$OUT/mt6835-lenovo-sycamore.dtb}
CMDLINE=${CMDLINE:-}
ENTER=${ENTER:-1}
WAIT=${WAIT:-120}
# U-Boot's one-shot flag (test_flag and test_magic_fastboot in mt6835.env).
FLAG=0x4816fff0
MAGIC=0x58544642

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
lz4 -q -d "$OUT/Image.lz4" "$tmp/Image"
args=(--header-version 2)
if [ "$DTB" != lk ]; then
	[ -f "$DTB" ] || { echo "no device tree: $DTB" >&2; exit 1; }
	args+=(--dtb "$DTB")
fi
[ -z "$CMDLINE" ] || args+=(--cmdline "$CMDLINE")

if [ "$ENTER" = 1 ]; then
	ssh "$T" "/root/poke $FLAG $MAGIC && systemctl --no-block reboot"
fi

# LK's fastboot has the same serial number; ask for U-Boot by its version.
echo "waiting for U-Boot fastboot (${WAIT} s)"
end=$((SECONDS + WAIT))
until timeout 3 fastboot getvar version-bootloader 2>&1 | grep -q U-Boot; do
	[ $SECONDS -lt $end ] || { echo "no U-Boot fastboot" >&2; exit 1; }
	python3 -c 'import time; time.sleep(1)'
done
fastboot getvar version-bootloader 2>&1 | head -1
fastboot "${args[@]}" boot "$tmp/Image" "$OUT/vendor_ramdisk.cpio"
