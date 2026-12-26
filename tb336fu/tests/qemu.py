#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
import os
import pathlib
import re
import select
import subprocess
import sys
import time

w = pathlib.Path(os.environ.get('W', '/var/tmp/pulse-tb336fu-2a'))
cmd = ['qemu-system-aarch64', '-machine', 'virt,gic-version=3', '-cpu', 'cortex-a76',
       '-m', '512M', '-smp', '2', '-nodefaults', '-no-reboot', '-display', 'none',
       '-serial', 'stdio', '-monitor', 'none', '-nic', 'none', '-accel', 'tcg',
       '-kernel', str(w/'virt/arch/arm64/boot/Image'), '-initrd', str(w/'ram/initramfs.cpio.gz'),
       '-append', 'console=ttyAMA0,115200 earlycon=pl011,0x9000000 rdinit=/init loglevel=7 kunit.enable=1 kunit.autorun=1 panic=1']
data = b''
sent = False
deadline = time.monotonic() + 120
with subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                      stderr=subprocess.STDOUT) as p:
    try:
        while p.poll() is None and time.monotonic() < deadline:
            if not select.select([p.stdout], [], [], 1)[0]:
                continue
            chunk = os.read(p.stdout.fileno(), 16384)
            if not chunk:
                break
            data += chunk
            if not sent and b'PULSE_SHELL_READY' in data:
                time.sleep(0.4)
                p.stdin.write(b'echo PROBE_$(uname -m); cat /proc/mounts; echo DONE_$$\n')
                p.stdin.flush()
                sent = True
            if re.search(rb'DONE_[0-9]+', data):
                break
    finally:
        p.terminate()
        try:
            p.wait(5)
        except subprocess.TimeoutExpired:
            p.kill()
        sys.stdout.buffer.write(data.replace(b'\r',b''))
for token in [b'PULSE_PID1=1', b'PULSE_SHELL_READY', b'PROBE_aarch64', b'PULSE_MEMORY',
              b'PULSE_DEVICES', b'PULSE_DT', b'linux,dummy-virt', b'PULSE_LOG', b'ok 1 pulse-sycamore', b'pass:5 fail:0 skip:0 total:5',
              b'proc /proc proc ro', b'sysfs /sys sysfs ro']:
    if token not in data:
        sys.exit(f'Missing {token!r}')
if re.search(rb'not ok |Kernel panic|PULSE_MOUNT_FAIL|/dev/(sd[a-z]|mmcblk|vd[a-z]|block/)',data):
    sys.exit('Unexpected test result or block device')
print('\nPASS: virt KUnit, read-only diagnostics and interactive shell')
