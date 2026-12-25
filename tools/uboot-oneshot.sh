#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-or-later
# uboot-oneshot.sh [LOG]: run the one-shot test of the U-Boot in boot_a once.
#
# Writes the test request (magic 0x58544553 at 0x4816fff0, the last word of
# the unused ramoops ftrace zone) from the running Linux and reboots
# normally. LK starts U-Boot, which clears the request, runs its "test_cmd"
# (board/mediatek/mt6835/mt6835.env) and boots Linux. If the test hangs,
# the watchdog resets the board and the next U-Boot finds no request, so
# the tablet comes back without the test; LK's watchdog dump flow then
# also wipes pstore, and only the screen shows how far the test got.
# Copies the new boot's pstore console (the test output, when it
# completed) to LOG (default: stdout).
#
# Environment: T (ssh target, default root@10.42.0.94).
set -eu
LOG=${1:-/dev/stdout}
T=${T:-root@10.42.0.94}
old=$(ssh "$T" cat /proc/sys/kernel/random/boot_id)
start=$(date +%s)
ssh "$T" '/root/poke 0x4816fff0 0x58544553 && systemctl --no-block reboot'
echo "test requested; waiting for Linux to come back" >&2
for i in $(seq 1 60); do
	sleep 5
	new=$(timeout 5 ssh -o ConnectTimeout=3 "$T" cat /proc/sys/kernel/random/boot_id 2>/dev/null) || continue
	if [ "$new" != "$old" ]; then
		echo "Linux is back after $(( $(date +%s) - start )) s" >&2
		ssh "$T" 'cat /sys/fs/pstore/console-ramoops-0' > "$LOG"
		exit 0
	fi
done
echo "no answer after 300 s: check the screen" >&2
exit 1
