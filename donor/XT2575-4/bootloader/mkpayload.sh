#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-or-later
# mkpayload.sh OUT [MKIMAGE]: pack the kernel of a mkimages.sh output
# directory for U-Boot as an "initrd payload": a FIT image holding the
# kernel, padded to 4 KiB, followed by OUT's bring-up initramfs.
#
# U-Boot (branch xt2575-uboot, mt6835_defconfig) looks for a FIT at the start
# of the initrd the previous stage loaded (/chosen linux,initrd-start), boots
# its kernel with the previous stage's device tree, and passes the rest of
# the initrd on as the initramfs. So the same file works as kexec's --initrd
# (uboot-kexec.sh) and as the vendor_boot ramdisk fragment when LK starts
# U-Boot from boot_a.
#
# The kernel is decompressed by U-Boot to 0x80000000 (free DRAM between the
# 0x7ffff000 and 0x8c000000 carve-outs, away from where LK or kexec place
# U-Boot and the initrd). U-Boot's LZ4 support reads the frame format only,
# so OUT's legacy-format Image.lz4 is recompressed.
#
# Writes OUT/uboot-payload.img (and OUT/uboot-payload.itb, the FIT alone).
set -eu
OUT=$1
MKIMAGE=${2:-$(dirname "$0")/../../work/uboot/build/tools/mkimage}
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
lz4 -q -d "$OUT/Image.lz4" "$tmp/Image"
lz4 -q -12 --favor-decSpeed "$tmp/Image" "$tmp/Image.lz4"
cat > "$tmp/payload.its" <<EOF
/dts-v1/;

/ {
	description = "xt2575 Linux payload for U-Boot";
	#address-cells = <1>;

	images {
		kernel {
			description = "Linux";
			data = /incbin/("$tmp/Image.lz4");
			type = "kernel";
			arch = "arm64";
			os = "linux";
			compression = "lz4";
			load = <0x80000000>;
			entry = <0x80000000>;
			hash {
				algo = "sha256";
			};
		};
	};

	configurations {
		default = "linux";
		linux {
			description = "Linux, device tree from the previous stage";
			kernel = "kernel";
		};
	};
};
EOF
"$MKIMAGE" -q -f "$tmp/payload.its" "$OUT/uboot-payload.itb"
size=$(stat -c %s "$OUT/uboot-payload.itb")
pad=$(( (size + 4095) / 4096 * 4096 ))
{ cat "$OUT/uboot-payload.itb"; head -c $((pad - size)) /dev/zero; cat "$OUT/vendor_ramdisk.cpio"; } > "$OUT/uboot-payload.img"
echo "FIT $size bytes (padded $pad) + initramfs $(stat -c %s "$OUT/vendor_ramdisk.cpio") bytes -> $OUT/uboot-payload.img"
