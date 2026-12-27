[ "$(getprop ro.product.model)" = TB336FU ] || exit 2
getconf PAGE_SIZE
for d in /sys/block/sd? /dev/block/by-name/preloader* /dev/block/mmcblk0boot?;do echo "$d $(readlink "$d")";done
echo 'OTA service state tokens'
dumpsys activity services com.lenovo.ota |grep -ioE 'UPDATE_STATUS_[A-Z_]+|MergeStatus[=: ]+[A-Z_]+'
echo end
lshal list 2>/dev/null | grep -oE 'android.hardware.boot@[0-9.]+::IBootControl/default' |sort -u
lshal debug android.hardware.boot@1.2::IBootControl/default 2>&1 |grep -ioE 'permission denied|error|failed|MergeStatus[=: ]+[A-Z_]+|merging|snapshotted|cancelled'
echo end
