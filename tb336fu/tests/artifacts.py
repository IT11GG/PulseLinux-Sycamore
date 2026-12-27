from pathlib import Path
import gzip,subprocess
profiles=('tb336fu_minimal','tb336fu_development','virt')
tree=Path('schema/arch/arm64/boot/dts/mediatek/mt6835-lenovo-tb336fu.dtb')
ram=Path('ram/initramfs.cpio.gz')
radio_paths='bt/btmtk_stp btif/btif_drv gen4m/wlan_drv_gen4m_6835 wlan-adaptor/wmt_chrdev_wifi wmt/wmt_drv'.split()

def required(w,radio):
    if radio not in ('0','1'): raise ValueError('RADIO must be 0 or 1')
    modules=[w/'ext'/(m+'.ko') for m in ('sgm41513d_monitor','upm7610_guard')]
    if radio=='1':
        modules.extend(w/'phase2c/clean'/(m+'.ko') for m in radio_paths)
    tables=[w/'tb336fu_development/Module.symvers',w/'ext/Module.symvers']
    tables.extend(p.parent/'Module.symvers' for p in modules[2:])
    files=[w/tree,w/ram,*modules,tables[0],w/'tb336fu_development/include/config/kernel.release']
    for p in profiles:
        files.extend(w/p/f for f in ('.config','vmlinux','arch/arm64/boot/Image'))
    return modules,tables,files

def inventory(w,radio):
    mods,tables,files=required(w,radio)
    for p in files+tables:
        if p.is_symlink() or not p.is_file() or (p in files and not p.stat().st_size):
            raise ValueError('missing or invalid '+str(p))
    found=set((w/'ext').glob('*.ko'))
    if radio=='1': found.update((w/'phase2c/clean').glob('*/*.ko'))
    if found!=set(mods): raise ValueError('unexpected modules')
    return mods,tables

def validate(w,radio):
    mods,tables=inventory(w,radio)
    for profile in profiles:
        with (w/profile/'arch/arm64/boot/Image').open('rb') as f:
            hdr=f.read(64)
        if hdr[56:60]!=b'ARM\x64' or not int.from_bytes(hdr[16:24],'little'):
            raise ValueError('invalid Image '+profile)
    for p in mods+[w/profile/'vmlinux' for profile in profiles]:
        with p.open('rb') as f:
            h=f.read(20)
        if h[:6]!=b'\x7fELF\x02\x01' or h[18:20]!=b'\xb7\x00':
            raise ValueError('wrong ELF '+str(p))
    listing=subprocess.check_output(['cpio','-it'],input=gzip.decompress((w/ram).read_bytes())).splitlines()
    if not {b'init',b'bin/busybox',b'bin/sh',b'dev/console'}<=set(listing):
        raise ValueError('incomplete initramfs')
    return mods,tables
