#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
import pathlib, os, subprocess, sys
w = pathlib.Path(os.environ.get('W','/var/tmp/pulse-tb336fu-2a'))
def cmd(*args):
    return subprocess.check_output(args, text=True).strip()
def require(ok, what):
    if not ok:
        sys.exit('FAIL: '+what)
for profile in ('tb336fu_minimal','tb336fu_development','virt'):
    directory = w/profile
    settings = (directory/'.config').read_text().splitlines()
    yes = 'ARM64 BLK_DEV_INITRD RD_GZIP PRINTK PROC_FS SYSFS BINFMT_SCRIPT BINFMT_ELF'
    no = 'SCSI_UFSHCD BLK_DEV_SD USB_SUPPORT TYPEC TYPEC_TCPM USB_MTU3'
    if profile == 'virt':
        yes += ' KUNIT SERIAL_AMBA_PL011_CONSOLE'
        no += ' ARCH_MEDIATEK'
    else:
        yes += ' ARCH_MEDIATEK'
        no += ' KUNIT'
        if profile.endswith('minimal'):
            no += ' I2C MMC MODULES NET DRM'
        else:
            yes += ' MODULES I2C POWER_SUPPLY DRM_MEDIATEK DRM_PANFROST DRM_PANEL_HIMAX_HX83102 TOUCHSCREEN_HIMAX_HX83102J WLAN CFG80211 BT SND_SOC_MT6835 MMC_MTK'
    for option in yes.split():
        require('CONFIG_'+option+'=y' in settings, profile+' needs '+option)
    for option in no.split():
        require(not any(s.startswith('CONFIG_'+option+'=') for s in settings), profile+' forbids '+option)
    require(not cmd('llvm-nm','-u',directory/'vmlinux'),profile+' undefined symbols')
    require((directory/'arch/arm64/boot/Image').stat().st_size > 0, profile)
    print('PASS',profile,'config, Image, zero undefined symbols')
import fcntl
lock = (w/"dt.lock").open("a")
fcntl.flock(lock, fcntl.LOCK_SH)
dt = w/'schema/arch/arm64/boot/dts/mediatek/mt6835-lenovo-tb336fu.dtb'
require(cmd('fdtget',dt,'/','compatible') == 'lenovo,tb336fu mediatek,mt6835','board')
require(not cmd('fdtget','-l',dt,'/reserved-memory'),'unverified carveout')
def walk(node):
    for leaf in cmd('fdtget','-l',dt,node).splitlines():
        child = node.rstrip('/')+'/'+leaf
        if leaf.split('@')[0] in ('charger','pmic','fuel-gauge','typec','touchscreen','panel','gpu','mmc','ufs','ufshci','usb','thermal-zones'):
            require(cmd('fdtget',dt,child,'status') == 'disabled',child)
            print('disabled',child)
        yield child
        yield from walk(child)
nodes = list(walk('/'))
require(sum('/charger@1a' in n for n in nodes) == 2,'two chargers')
require(any(n.endswith('/typec@60') for n in nodes),'Type-C guard')
require(not any(n.endswith('/wifi@18000000') for n in nodes),'unverified EMI')
print('PASS: board identity, carveouts and disabled nodes')
exports = set()
radio_dir = pathlib.Path(os.getenv('RADIO_DIR',w/'phase2c/clean'))
mods = list((w/'ext').glob('*.ko'))
tables = [w/'tb336fu_development/Module.symvers']
if os.getenv('RADIO','1') == '1':
    mods += list(radio_dir.glob('*/*.ko'))
    tables += list(radio_dir.glob('*/Module.symvers'))
    require(len(mods)==7,'expected five radio and two experimental modules')
for f in tables:
    exports.update(line.split()[1] for line in f.read_text().splitlines())
release = (w/'tb336fu_development/include/config/kernel.release').read_text().strip()
for module in sorted(mods):
    deps = cmd('modinfo','-F','depends',module)
    require(cmd('modinfo','-F','vermagic',module).split()[0]==release, module.name)
    refs = {s.split()[-1] for s in cmd('llvm-nm','-u',module).splitlines() if s.startswith('U ') or ' U ' in s}
    require(not (refs - exports),f'{module}: missing {refs - exports}')
    print('PASS', module.name, len(refs),'imports resolved, depends:', deps or '(built-ins)')
