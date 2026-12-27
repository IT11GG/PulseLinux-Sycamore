#!/bin/bash
set -eu
# Input: local Phase 2D.1 build directory
cfg="$1/tb336fu_minimal/.config"
dt="$1/schema/arch/arm64/boot/dts/mediatek/mt6835-lenovo-tb336fu.dtb"
python3 scripts/layout.py inspect "$1/tb336fu_minimal/arch/arm64/boot/Image" "$dt" "$1/ram/initramfs.cpio.gz"
for sym in ARM64 BLK_DEV_INITRD PM NET SCSI THERMAL WATCHDOG REGULATOR DRM USB_SUPPORT MMC DUMMY_CONSOLE SERIAL_8250_MT6577;do
 grep -E "^(# )?CONFIG_$sym(=| )" "$cfg" || echo "$sym absent"
done
walk(){
 local path="$1" node status
 status=$(fdtget "$dt" "$path" status 2>/dev/null || echo default)
 case "$path" in
 *watchdog@*|*thermal-sensor@*|*pmic@*|*gpu@*|*panel@*|*touchscreen@*|*mmc@*|*ufs*@*|*serial@*|*consys@*) echo "$path $status";;
 esac
 for node in $(fdtget -l "$dt" "$path"); do walk "${path%/}/$node";done
}
walk /
grep -n 'sleep 60' "$1/ram/init"
