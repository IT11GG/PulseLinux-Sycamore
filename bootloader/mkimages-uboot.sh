#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
# mkimages-uboot.sh SRC U-BOOT.BIN DST: turn a mkimages.sh image set into
# one where LK starts U-Boot and U-Boot boots the kernel.
#
#   DST/boot.img        kernel = U-Boot (legacy-format LZ4, which LK
#                       decompresses as it does Image.lz4), AVB footer
#   DST/vendor_boot.img SRC's DTB and vendor command line; the ramdisk is
#                       the U-Boot payload (mkpayload.sh): a FIT with SRC's
#                       kernel, then SRC's bring-up initramfs
#   DST/dtbo.img, vbmeta.img, slotA-boot-range.img, SHA256SUMS as in
#                       mkimages.sh, so flash-slot-a.sh takes DST as is
#
# LK loads the vendor_boot ramdisk (and init_boot's after it) and passes it
# in /chosen linux,initrd-start/-end; U-Boot finds the FIT there, boots its
# kernel with LK's device tree and passes the rest on as the initramfs, so
# Linux sees the same initramfs as with SRC.
#
# Same tool variables as mkimages.sh (LINEAGE, MKBOOTIMG, AVBTOOL, AVBKEY,
# INIT_BOOT, WORK); MKIMAGE is U-Boot's mkimage.
set -euo pipefail

HERE=$(cd "$(dirname "$0")" && pwd)
WORK=${WORK:-$(cd "$HERE/../.." && pwd)/work/mainline}
LINEAGE=${LINEAGE:-$HOME/devel/xt2415v/lineage}
MKBOOTIMG=${MKBOOTIMG:-$LINEAGE/system/tools/mkbootimg/mkbootimg.py}
AVBTOOL=${AVBTOOL:-$LINEAGE/external/avb/avbtool.py}
AVBKEY=${AVBKEY:-$LINEAGE/external/avb/test/data/testkey_rsa4096.pem}
INIT_BOOT=${INIT_BOOT:-$WORK/slotA-bootset/init_boot.img}
MKIMAGE=${MKIMAGE:-$HERE/../../work/uboot/build/tools/mkimage}
SRC=$1
UBOOT=$2
DST=$3
for f in "$MKBOOTIMG" "$AVBTOOL" "$AVBKEY" "$INIT_BOOT" "$MKIMAGE" "$UBOOT" \
	"$SRC/Image.lz4" "$SRC/vendor_ramdisk.cpio" "$SRC/vendor_dtb.img" \
	"$SRC/vendor_boot.img" "$SRC/dtbo.img"; do
	[ -f "$f" ] || { echo "missing: $f" >&2; exit 1; }
done

# Partition sizes on this device (slot A), as in mkimages.sh.
BOOT_SIZE=$((64 * 1024 * 1024))
VENDOR_BOOT_SIZE=$((64 * 1024 * 1024))
DTBO_SIZE=$((8 * 1024 * 1024))

mkdir -p "$DST"
cp "$SRC/Image.lz4" "$SRC/vendor_ramdisk.cpio" "$SRC/vendor_dtb.img" \
	"$SRC/dtbo.img" "$DST/"
cp "$UBOOT" "$DST/u-boot.bin"

# The vendor command line from SRC's vendor_boot header (v4: magic,
# version, page size, kernel and ramdisk addresses, ramdisk size, then
# the 2048-byte command line at offset 28).
VENDOR_CMDLINE=$(python3 -c '
import sys
h = open(sys.argv[1], "rb").read(28 + 2048)
assert h[:8] == b"VNDRBOOT"
print(h[28:].split(b"\0")[0].decode())' "$SRC/vendor_boot.img")
echo "vendor cmdline: $VENDOR_CMDLINE"

echo "== U-Boot payload"
bash "$HERE/mkpayload.sh" "$DST" "$MKIMAGE"
lz4 -q -f -l -12 "$DST/u-boot.bin" "$DST/u-boot.lz4"

echo "== boot images"
python3 "$MKBOOTIMG" --header_version 4 --os_version 17.0.0 \
	--os_patch_level 2026-11 --kernel "$DST/u-boot.lz4" --cmdline '' \
	--output "$DST/boot.img"
python3 "$MKBOOTIMG" --header_version 4 --pagesize 0x1000 --base 0 \
	--kernel_offset 0x40000000 --ramdisk_offset 0x66f00000 \
	--tags_offset 0x47c80000 --dtb_offset 0x47c80000 \
	--vendor_cmdline "$VENDOR_CMDLINE" --board '' --dtb "$DST/vendor_dtb.img" \
	--ramdisk_type 1 --ramdisk_name '' \
	--vendor_ramdisk_fragment "$DST/uboot-payload.img" \
	--vendor_boot "$DST/vendor_boot.img"

echo "== AVB"
salt() { printf 'xt2575-%s' "$1" | sha256sum | cut -c1-64; }
python3 "$AVBTOOL" add_hash_footer --image "$DST/boot.img" \
	--partition_size $BOOT_SIZE --partition_name boot \
	--salt "$(salt boot)"
python3 "$AVBTOOL" add_hash_footer --image "$DST/vendor_boot.img" \
	--partition_size $VENDOR_BOOT_SIZE --partition_name vendor_boot \
	--salt "$(salt vendor_boot)"
python3 "$AVBTOOL" make_vbmeta_image --output "$DST/vbmeta.img" \
	--key "$AVBKEY" --algorithm SHA256_RSA4096 \
	--include_descriptors_from_image "$DST/boot.img" \
	--include_descriptors_from_image "$DST/vendor_boot.img" \
	--include_descriptors_from_image "$DST/dtbo.img" \
	--include_descriptors_from_image "$INIT_BOOT"

echo "== slot A boot range"
cat "$DST/boot.img" "$DST/vendor_boot.img" "$INIT_BOOT" "$DST/dtbo.img" \
	> "$DST/slotA-boot-range.img"
test "$(stat -c %s "$DST/slotA-boot-range.img")" -eq $((0x9000000))

(cd "$DST" && sha256sum boot.img vendor_boot.img dtbo.img vbmeta.img \
	slotA-boot-range.img > SHA256SUMS)
echo "== done: $DST"
