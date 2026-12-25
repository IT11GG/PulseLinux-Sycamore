#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (c) 2026 Haipeng Lin <jimmie.lin@gmail.com>
"""Talk to U-Boot's USB ACM console from the host.

uboot-acm.py [-w WAIT] [-t TIMEOUT] [-l LOG] [CMD ...]

Waits up to WAIT seconds (default 120) for U-Boot's CDC ACM gadget
(VID:PID 1d6b:0104, the U-Boot build's USB_GADGET_VENDOR_NUM and
USB_GADGET_PRODUCT_NUM) to appear, opens its tty (opening it is what
U-Boot waits for before the console moves to USB), waits for the "=> "
prompt and runs each CMD in turn, printing everything U-Boot sends. A CMD
that boots or resets ("boot", "reset", "run boot_ufs", ...) ends the
session once its output stops (TIMEOUT seconds without a prompt). Without
CMDs it only prints up to the first prompt. Everything received is also
appended to LOG when given.
"""
import argparse
import glob
import os
import select
import sys
import termios
import time
import tty

VIDPID = ("1d6b", "0104")
PROMPT = b"=> "


def find_tty():
    for dev in glob.glob("/sys/class/tty/ttyACM*"):
        # device -> the interface; its parent is the USB device.
        usb = os.path.realpath(os.path.join(dev, "device", ".."))
        try:
            vid = open(os.path.join(usb, "idVendor")).read().strip()
            pid = open(os.path.join(usb, "idProduct")).read().strip()
        except OSError:
            continue
        if (vid, pid) == VIDPID:
            return "/dev/" + os.path.basename(dev)
    return None


class Port:
    def __init__(self, path, log):
        self.fd = os.open(path, os.O_RDWR | os.O_NOCTTY)
        tty.setraw(self.fd)
        a = termios.tcgetattr(self.fd)
        a[3] &= ~termios.ECHO
        termios.tcsetattr(self.fd, termios.TCSANOW, a)
        self.log = open(log, "ab", buffering=0) if log else None

    def read_until(self, pattern, timeout):
        """Reads until pattern ends the data received; returns (data, found)."""
        buf = b""
        end = time.monotonic() + timeout
        while True:
            left = end - time.monotonic()
            if left <= 0:
                return buf, False
            r, _, _ = select.select([self.fd], [], [], left)
            if not r:
                continue
            try:
                b = os.read(self.fd, 4096)
            except OSError:
                return buf, False   # device went away (boot, reset)
            if not b:
                return buf, False
            buf += b
            sys.stdout.buffer.write(b)
            sys.stdout.flush()
            if self.log:
                self.log.write(b)
            if buf.endswith(pattern):
                return buf, True

    def send(self, line):
        os.write(self.fd, line.encode() + b"\r")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-w", "--wait", type=float, default=120)
    ap.add_argument("-t", "--timeout", type=float, default=20)
    ap.add_argument("-l", "--log")
    ap.add_argument("cmds", nargs="*")
    args = ap.parse_args()

    end = time.monotonic() + args.wait
    path = None
    while time.monotonic() < end:
        path = find_tty()
        if path:
            break
        time.sleep(0.2)
    if not path:
        print(f"no {VIDPID[0]}:{VIDPID[1]} tty after {args.wait} s",
              file=sys.stderr)
        return 1
    # The tty node can appear before udev has made it accessible.
    for _ in range(25):
        try:
            port = Port(path, args.log)
            break
        except PermissionError:
            time.sleep(0.2)
    else:
        port = Port(path, args.log)
    print(f"--- opened {path}", file=sys.stderr)

    _, ok = port.read_until(PROMPT, args.timeout)
    if not ok:
        # The prompt may have gone out before the port was open: ask for a
        # new one with Ctrl-C. (An empty line would repeat the last command.)
        os.write(port.fd, b"\x03")
        _, ok = port.read_until(PROMPT, args.timeout)
    if not ok:
        print("\n--- no prompt", file=sys.stderr)
        return 2
    for c in args.cmds:
        port.send(c)
        _, ok = port.read_until(PROMPT, args.timeout)
        if not ok:
            print(f"\n--- no prompt after '{c}'", file=sys.stderr)
            return 0 if c is args.cmds[-1] else 2
    print(file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
