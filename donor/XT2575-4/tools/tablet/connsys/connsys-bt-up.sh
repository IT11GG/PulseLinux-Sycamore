#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-or-later
# Load the MT6835 CONNSYS Bluetooth driver, which registers a normal HCI
# controller (hci0) for BlueZ. The WMT core must be running already:
# connsys-up.sh starts it.
#
# The chip has no address of its own. The factory one is in the first six
# bytes of the stock Bluetooth NVRAM record (nvdata APCFG/APRDEB/BT_Addr),
# most significant byte first; NV is a copy of that record.
set -e
M=/lib/modules/$(uname -r)/extra/connsys
NV=/etc/connsys/bt-nvram.bin
grep -q '^btmtk_stp ' /proc/modules && exit 0
addr=
[ -s $NV ] && addr=$(od -An -tx1 -N6 $NV | sed 's/^ *//; s/ /:/g')
case $addr in
??:??:??:??:??:??) ;;
*) addr= ;;
esac
if [ -z "$addr" ] || [ "$addr" = 00:00:00:00:00:00 ]; then
	echo "no factory address in $NV, using the firmware's default" >&2
	exec insmod $M/btmtk_stp.ko
fi
exec insmod $M/btmtk_stp.ko bdaddr="$addr"
