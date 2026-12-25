# U-Boot after LK (optional)

Without U-Boot, every kernel goes into `boot_a` through LK's fastboot:
Lenovo's LK has no `fastboot boot`, and a kernel that doesn't boot needs a
flash to replace it (see [booting.md](booting.md)). With
[U-Boot](https://u-boot.org) as a second stage, the chain becomes

```
preloader → LK → U-Boot (in boot_a) → Linux (from /boot on the root filesystem)
```

and you get:

- **kernels as files:** `/boot/extlinux/extlinux.conf` on the Arch root
  filesystem, with the kernel, initramfs and device tree in `/boot/xt2575/`.
  Installing a kernel is copying files plus a reboot, with no flashing;
- **the previous kernel** one menu entry away;
- **the kernel's own device tree** (`mt6835-lenovo-sycamore.dtb` as built),
  instead of the one in `vendor_boot` with the LK-only nodes merged in. A
  device-tree change is a file copy too;
- **a boot menu on the hardware keys:** volume up/down move, power selects;
- **`fastboot boot`**, for a one-off test of a kernel without installing or
  flashing anything;
- a console on the screen, in the next Linux's pstore, and over USB on request.

**U-Boot never writes to storage.** ext4 write support is off, there is no
`scsi write`, and fastboot has no `flash` or `erase`. Kernels in `/boot`
are installed from Linux. U-Boot only reads the PMIC as well (its SPMI
drivers refuse writes).

This is a bring-up port: the patches are carried here until the MT6835
device tree is in mainline Linux (see [Upstreaming](#upstreaming)).

## What works

| | |
|---|---|
| Boot | started by LK in place of a kernel; LK's device tree is U-Boot's control device tree; memory map from LK's `/memory` and `/reserved-memory` |
| Console | LK's framebuffer (upright), the Linux ramoops console zone (shows up as the next boot's `/sys/fs/pstore/console-ramoops-0`), USB CDC ACM on request |
| Storage | UFS (read only): extlinux from the `userdata` partition |
| Keys | volume up (GPIO), power and volume down (MT6377 PMIC over SPMI, read only) |
| USB | gadget mode (`mtu3`): ACM console, fastboot |
| Watchdog | kept running and serviced, handed over running to Linux |
| Reset | PSCI `SYSTEM_RESET` |

U-Boot has no clock or power-domain drivers for MT6835. It relies on the
state LK leaves: UFS, USB and the display are powered and clocked when LK
starts it. Before enabling a USB clock, U-Boot checks that LK left it on
(read only), and fails instead of touching it.

## Building

The patches in [`../bootloader/u-boot-patches/`](../bootloader/u-boot-patches/)
apply to U-Boot `master` at `901903cd` (2027.01-rc4):

```bash
git clone https://source.denx.de/u-boot/u-boot.git && cd u-boot
git checkout -b xt2575-uboot 901903cd
git am /path/to/xt2575-mainline/bootloader/u-boot-patches/*.patch
export CROSS_COMPILE=aarch64-linux-gnu-
make O=../build mt6835_defconfig
make O=../build -j$(nproc)
```

The result is `../build/u-boot.bin`. `../build/tools/mkimage` is used by
the image scripts below.

## Installing

U-Boot goes into `boot_a` in place of the kernel. Start from a working
`mkimages.sh` output directory (`OUT`), built with `XTROOT=userdata` and
already booting Linux from the root filesystem:

```bash
# 1. Slot-A image set with U-Boot (same layout as mkimages.sh writes)
MKIMAGE=../build/tools/mkimage bootloader/mkimages-uboot.sh OUT ../build/u-boot.bin OUT-uboot
# 2. Flash it from LK's fastboot (as for any slot-A image set)
#    boot_a, vendor_boot_a, dtbo_a, vbmeta_a from OUT-uboot
# 3. Once Linux is up (from the fallback payload, below), install the kernel
#    set into /boot over ssh
T=root@<tablet> bootloader/install-boot.sh OUT
```

`mkimages-uboot.sh SRC U-BOOT.BIN DST` takes the same tool variables as
`mkimages.sh` (`LINEAGE` or `MKBOOTIMG`/`AVBTOOL`/`AVBKEY`, `INIT_BOOT`):

- `boot.img` holds U-Boot as legacy-format LZ4, because LK refuses a
  kernel without a compression magic;
- `vendor_boot.img` keeps SRC's DTB (with the LK overlay, which LK itself
  needs) and vendor command line;
- the `vendor_boot` ramdisk is the **fallback payload** (`mkpayload.sh`): a
  FIT with SRC's kernel, followed by SRC's bring-up initramfs. U-Boot finds it
  through LK's `/chosen linux,initrd-start` and boots it when `/boot` has
  nothing bootable. A freshly flashed U-Boot therefore boots SRC's kernel
  even before anything is installed in `/boot`.

To go back to LK booting the kernel directly, flash a plain `mkimages.sh`
output again.

## Kernels in /boot

`install-boot.sh OUT` copies OUT's kernel (decompressed), bring-up
initramfs and DTB into `/boot/xt2575/` over ssh. The set they replace moves
to `/boot/xt2575.prev/`. The script writes `/boot/extlinux/extlinux.conf`:

| Entry | Boots |
|---|---|
| `xt2575` (default) | the new set, with its own DTB (`fdt` line) |
| `xt2575-lkdt` | the new set, with LK's device tree (no `fdt` line), as when LK boots the kernel |
| `previous` | the set before, with its DTB if it has one |

No entry has an `append` line: the kernel gets LK's command line (from
`vendor_boot`, plus what LK adds).

- **`DTB=<file>`** installs another device tree with OUT's kernel, so a DT
  change is tested without rebuilding the images or flashing anything.
- **`DEFAULT=<entry>`** picks the default entry.
- U-Boot doesn't replay the ext4 journal. The script therefore ends with
  `sync; fsfreeze -f /; fsfreeze -u /`, which writes the files back in place.
  Keep that in mind if you copy files into `/boot` by hand.

**What U-Boot adds to the DTB from `/boot`.** LK writes data into its
device tree at every boot that depends on the DRAM size or the boot, and that
no DTS can hold. U-Boot's `ft_board_setup()` copies it into the loaded DTB,
adding only what that tree lacks:

- the size of `/memory`;
- LK's 37 `mblock-*` carve-outs under `/reserved-memory` (TF-A, TEE, SCP,
  CONNSYS, ...), with their phandles renumbered;
- the `/chosen` properties (framebuffer, boot mode, ramoops, command line),
  except the initrd range, which U-Boot sets itself;
- the root nodes `/firmware`, `/bootprof` and `/debug-kinfo`;
- the Wi-Fi node's `memory-region` link;
- the CONNSYS EMI carve-out in the consys node (`emi-addr`, `emi-size`), which
  Wi-Fi needs.

Compared with a boot on LK's device tree, `/chosen`, `/memory` and the
carve-outs come out the same. The LK-only nodes (`scp`, `vcp`, `emi*`,
`product_region`) stay out of the kernel's DTB.

## Boot menu

U-Boot shows its menu on every boot, for 2 seconds. Any key stops the
countdown. Volume up and down move, power selects.

| Entry | |
|---|---|
| 1. Linux | the default extlinux entry |
| 2. Linux, previous kernel | extlinux entry `previous` |
| 3. Linux, device tree from LK | extlinux entry `xt2575-lkdt`, for a DTB that does not boot |
| 4. Linux from vendor_boot (payload) | the fallback payload in `vendor_boot` |
| 5. Fastboot (U-Boot) | see below; any key leaves it and brings the menu back |
| 6. USB console | adds a CDC ACM console on the USB-C port |
| 7. LK fastboot | restarts into LK's fastboot (for flashing) |
| 8. Restart | |

When there is nothing to boot (no `/boot` entry boots and no payload), U-Boot
restarts into LK's fastboot instead of looping.

There is **no automatic fallback** to the previous kernel: a kernel that
hangs or panics on every boot needs the menu (entries 2 or 3). A boot counter
needs a counter that survives a watchdog reset. LK's watchdog handling clears
the ramoops region, and the watchdog's non-reset registers didn't work either.
Writing `NONRST_REG` made the next boot abnormal. The preloader/LK clear
the free-looking bits of `NONRST_REG2` before U-Boot starts, and setting
some of them made LK wipe ramoops.

## Fastboot

U-Boot's fastboot does `boot` and `getvar`, plus `continue` and `reboot`.
`flash` and `erase` answer "Unsupported command". It takes the Android boot
image that host `fastboot` builds from a kernel and a ramdisk:

```bash
fastboot boot Image initramfs.cpio                                    # LK's device tree
fastboot --header-version 2 --dtb board.dtb boot Image initramfs.cpio  # this DTB, with LK's data added
fastboot getvar version-bootloader                                    # "U-Boot ..."
```

- The load addresses in the image are ignored. The kernel goes to
  0x80000000, and an uncompressed `Image` is fine.
- An empty command line in the image keeps LK's. A non-empty one replaces
  it.
- The download buffer is 256 MiB.
- U-Boot's fastboot reports the same serial number as LK's. Ask
  `getvar version-bootloader` to tell them apart.
- U-Boot stops its USB gadget before the kernel starts.

`bootloader/fastboot-boot.sh OUT` does the whole round trip from a running
Linux:
1. It reboots the tablet into U-Boot's fastboot (using the one-shot flag
   below).
2. It waits for U-Boot to answer.
3. It boots OUT's kernel, initramfs and DTB.

Use `DTB=lk` for LK's device tree, `CMDLINE=` for a command line, and
`ENTER=0` if fastboot is already waiting. Nothing is installed, and the next
boot is the normal one.

## Bring-up hooks and host tools

- **One-shot request:** from Linux, write `0x58544553` to physical
  `0x4816fff0` (the last word of the unused ramoops ftrace zone) and reboot
  normally. U-Boot clears the word, then runs `test_cmd` (start the USB
  console and stay at the prompt). `0x58544642` starts fastboot instead.
  A test that hangs ends in a watchdog reset, and the next boot is the
  normal one. The scripts write the word with `/root/poke`, built from
  `tools/tablet/peek.c` (build line at its top; `poke` is a link to
  `peek`).
- **`tools/uboot-acm.py`** waits for U-Boot's ACM port (`1d6b:0104`),
  opens it (U-Boot waits for that), and runs commands at the `=>` prompt.
  For example, `tools/uboot-acm.py -w 180 'version' 'run boot_ufs'`.
- **`tools/uboot-oneshot.sh`** does the one-shot reboot and copies the new
  boot's pstore console.
- `udev/70-mtk-preloader.rules` covers U-Boot's gadget too.

Things to know at U-Boot's prompt (hush):
- there is no `>/dev/null`;
- an empty line repeats the last command.

## Memory map

| Range | Use |
|---|---|
| 0x48090000–0x4816ffff | ramoops (console zone at 0x4811f000, one-shot word at 0x4816fff0) |
| 0x80000000 | kernel (`kernel_addr_r`) |
| 0x88000000 | initramfs from extlinux (`ramdisk_addr_r`) |
| 0x8b000000, 0x8b100000, 0x8b200000 | `scriptaddr` (the extlinux file), `pxefile_addr_r`, `fdt_addr_r` (the DTB from `/boot`) |
| 0xa0000000–0xafffffff | fastboot download buffer |
| below 0xfc000000 | U-Boot after relocation |

The 0x80000000–0x8c000000 and 0x9fff0000–0xbeb00000 gaps are free of LK's
carve-outs on this 8 GiB unit. The carve-outs move with the DRAM size, so
check the `reserved-memory` regions U-Boot prints if your unit differs.

## Upstreaming

For now the patches are carried here and rebased as needed. The MT6835
target (`arch/arm/mach-mediatek/mt6835/`, the board environment and the
defconfig) and its drivers can go upstream once the MT6835 device tree is
in mainline Linux, at least in `linux-next`. Several patches are generic and
could go upstream on their own:

| Patch | |
|---|---|
| `serial: add a console in a Linux ramoops console zone`, `serial: pstore: append ...` | a console for devices without a UART |
| `watchdog: mtk_wdt: allow timeouts up to 31 seconds` | the counter is 11 bits, as in Linux |
| `video: make 32-bit XRGB colours opaque` | for framebuffers scanned out with per-pixel alpha |
| `ufs: retry the host controller enable like Linux` | |
| `button: gpio: skip switches in gpio-keys` | `EV_SW` children (lid, hall sensors) are not buttons |
| `boot: fdt: optionally keep the control device tree's reserved memory` | for control device trees from a previous-stage bootloader |
| `boot: android: copy an uncompressed kernel to kernel_addr_r too` | with `ANDROID_BOOT_IMAGE_IGNORE_BLOB_ADDR`, an in-place arm64 `Image` was moved over the ramdisk and DTB |

The PMIF/SPMI, PMIC and PMIC-key drivers are read only. They would need
write support and binding review first. The pin controller driver is
generated from the Linux driver's tables
(`bootloader/gen-uboot-mt6835-pinctrl.py`).
