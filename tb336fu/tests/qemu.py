#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
import os
import pathlib
import re
import select
import subprocess
import sys
import time

w = pathlib.Path(os.environ.get("W","."))
cmd = ['qemu-system-aarch64', '-machine', 'virt,gic-version=3', '-cpu', 'cortex-a76',
       '-m', '512M', '-smp', '2', '-nodefaults', '-no-reboot', '-display', 'none',
       '-serial', 'stdio', '-monitor', 'none', '-nic', 'none', '-accel', 'tcg',
       '-kernel', str(w/'virt/arch/arm64/boot/Image'), '-initrd', str(w/'ram/initramfs.cpio.gz'),
       '-append', 'console=ttyAMA0,115200 earlycon=pl011,0x9000000 rdinit=/init loglevel=7 kunit.enable=1 kunit.autorun=1 panic=1']
import secrets
import signal

fatal = re.compile(rb'Kernel panic|Oops:|BUG:|not ok\b|fail:[1-9]|PULSE_MOUNT_FAIL|/dev/(sd[a-z]|mmcblk|vd[a-z]|block/)',re.I)
boot = [rb'Linux version \S+-tb336fu-virt\S* .*',rb'# pulse-sycamore: pass:6 fail:0 skip:0 total:6',
        rb'ok 1 pulse-sycamore',rb'Run /init as init process',rb'PULSE_PID1=1',
        rb'PULSE_MEMORY',rb'PULSE_DT',rb'linux,dummy-virt',rb'PULSE_DEVICES',
        rb'PULSE_LOG',rb'PULSE_SHELL_READY']

def run(command, timeout=120, output=None):
    nonce = secrets.token_hex(16).encode()
    # A console echo cannot supply either full response line.
    probe = (b"printf '\\nPROBE_%s\\n' \"$(uname -m)\" && cat /proc/mounts && "
             b"printf 'DONE_%s%s_%s\\n' "+nonce[:16]+b" "+nonce[16:]+b" \"$$\"\n")
    expected = boot + [rb'PROBE_aarch64', rb'proc /proc proc ro(?:,\S+)? 0 0',
                       rb'sysfs /sys sysfs ro(?:,\S+)? 0 0',rb'DONE_'+nonce+rb'_[1-9][0-9]*']
    deadline = time.monotonic()+timeout
    p = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, start_new_session=True)
    data = bytearray()
    partial = b''
    i = 0
    try:
        while True:
            left = deadline-time.monotonic()
            if left <= 0 or not select.select([p.stdout],[],[],left)[0]:
                raise RuntimeError('timeout')
            chunk = os.read(p.stdout.fileno(),65536)
            if not chunk:
                raise RuntimeError('EOF before completion')
            data.extend(chunk)
            if len(data)>8*1024*1024:
                raise RuntimeError('oversize console')
            lines = (partial+chunk).split(b'\n')
            partial = lines.pop()
            if any(fatal.search(line) for line in lines+[partial]):
                raise RuntimeError('kernel, KUnit or device failure')
            sent = i >= len(boot)
            for line in lines:
                line = re.sub(rb'^\[\s*\d+\.\d+\]\s*',b'',line.rstrip(b'\r'))
                if b'PULSE_SHELL_READY' in line and (line != boot[-1] or i != len(boot)-1):
                    raise RuntimeError('malformed or premature shell banner')
                if i < len(expected) and re.fullmatch(expected[i],line):
                    i += 1
                    if i == len(boot):
                        # Ignore any pre-existing output in this read.
                        p.stdin.write(probe)
                        p.stdin.flush()
                        break
            if sent and i == len(expected):
                if p.poll() is not None:
                    raise RuntimeError('unexpected exit')
                return
    finally:
        for sig in (signal.SIGTERM,signal.SIGKILL):
            try:
                os.killpg(p.pid,sig)
            except ProcessLookupError:
                break
            if sig == signal.SIGTERM:
                try:
                    p.wait(timeout=1)
                except subprocess.TimeoutExpired:
                    pass
        p.wait()
        p.stdin.close()
        p.stdout.close()
        if output is not None:
            output.write(data.replace(b'\r',b''))

if __name__ == '__main__':
    run(cmd,output=sys.stdout.buffer)
    print('\nPASS: virt KUnit 6/6, PID1 and interactive challenge completed')
