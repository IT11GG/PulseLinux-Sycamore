# Android shell, stdout only. Use one authorized tablet.
[ "$(getprop ro.product.model)" = TB336FU ] || exit 2
for p in ro.product.model ro.build.version.incremental ro.build.version.release ro.boot.slot_suffix ro.boot.flash.locked ro.boot.verifiedbootstate ro.boot.vbmeta.device_state ro.virtual_ab.enabled ro.virtual_ab.compression.enabled init.svc.update_engine ro.boot.boot_devices sys.boot_completed ro.boot.snapshot_merge_status; do echo "$p=$(getprop "$p")"; done
for n in boot_a boot_b vendor_boot_a vendor_boot_b init_boot_a init_boot_b dtbo_a dtbo_b vbmeta_a vbmeta_b vbmeta_system_a vbmeta_system_b vbmeta_vendor_a vbmeta_vendor_b metadata super userdata lk_a lk_b preloader_a preloader_b; do
 d=$(readlink /dev/block/by-name/$n)
 echo "node $n ${d##*/}"
 [ -n "$d" ] || continue
 cat /sys/class/block/${d##*/}/{start,size} 2>&1
 blockdev --getsize64 /dev/block/by-name/$n 2>&1
done
for d in /sys/block/sd?;do echo "disk ${d##*/}";cat "$d/size" "$d/queue/logical_block_size" "$d/device/lun" 2>&1;done
head -3 /proc/partitions
for c in bootctl snapshotctl update_engine_client;do command -v "$c" || echo "$c absent";done
dumpsys -l |grep -Ei 'update|snapshot|ota|boot|gsid'
pm list packages |grep -Ei '^package:.*(lenovo|zui|mtk|mediatek).*(ota|update|upgrade)'
dumpsys package com.lenovo.ota |grep -E "versionName=|versionCode=" |head -2
for s in android.os.UpdateEngineService android.os.UpdateEngineStableService system_update;do
 echo "$s"
 dumpsys "$s" 2>&1 | grep -ioE 'FAILED_TRANSACTION|permission denied|merge_status[= :]+[A-Z_]+|UPDATE_STATUS_[A-Z_]+'
done
echo "logcat recognized states"
logcat -b all -d -s update_engine |grep -ioE 'UPDATE_STATUS_[A-Z_]+|merge (completed|failed|finished)|MergeStatus[=: ]+[A-Z_]+' |tail -12
ls /dev/block/mapper |grep cow
for i in 0 1;do echo "LP $i"; lpdump --slot=$i 2>&1 |grep -Ei 'Metadata slot count|Name: .*cow|Flags:|Partition name: super|Size: .*bytes|denied|error' |head -25;done
grep -E '^(MemTotal|CmaTotal)' /proc/meminfo
grep -E 'zone +[A-Z]|^ +((start_pfn:?|spanned|present|managed|cma) )' /proc/zoneinfo |head -24
cd /sys/firmware/devicetree/base || exit 3
for f in memory/reg memory/mblock_info $(ls reserved-memory |grep "^mblock-" |sed "s@.*@reserved-memory/&/reg@");do
 echo "$f"; od -An -tx1 -N64 "$f" 2>&1
done
[ -r /sys/firmware/fdt ] && echo readable || echo 'no readable FDT'
