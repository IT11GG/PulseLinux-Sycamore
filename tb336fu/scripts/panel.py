#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Audit the BOE profile. No vendor command bytes are exported."""
import re,hashlib,sys,subprocess,os,tempfile,struct,json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
src=Path(os.environ.get('W','/var/tmp/pulse-tb336fu-2a'))/'kernel/drivers/gpu/drm/panel/panel-himax-hx83102.c'
def digest(packets):
    return hashlib.sha256(b''.join(bytes([len(p)])+p for p in packets)).hexdigest()
def commands():
    text=src.read_text()
    cmd={k:int(v,16) for k,v in re.findall(r'#define\s+(HX83102_\w+)\s+(0x[0-9a-fA-F]+)',text)}
    cmd.update(MIPI_DCS_SET_TEAR_ON=0x35,MIPI_DCS_EXIT_SLEEP_MODE=0x11,MIPI_DCS_SET_DISPLAY_ON=0x29)
    body=text.split('static int boe_sycamore_init(')[1].split('return dsi_ctx')[0]
    seq=[]
    for row in re.findall(r'write_seq_multi\(&dsi_ctx,\s*([^;]+?)\);',body):
        seq.append(bytes(cmd[t] if t in cmd else int(t,0) for t in map(str.strip,row.split(','))))
    return seq
def factory(ko):
    sha=hashlib.sha256(ko.read_bytes()).hexdigest()
    if sha!='fa65d8686f47d73a1ce645489d9cfb8317b9dfe5614555493659cac56445a736': raise ValueError('unknown panel module')
    with tempfile.TemporaryDirectory() as d:
        def section(name):
            out=Path(d)/name
            subprocess.run(['llvm-objcopy','-O','binary','--only-section=.'+name,ko,out],check=True)
            return out.read_bytes()
        ro=section('rodata')
        data=section('data')
    sym=subprocess.check_output(['llvm-nm','-S',ko],text=True)
    asm=subprocess.check_output(['llvm-objdump','-dr',ko],text=True)
    body=asm.split('<lcm_prepare>:')[1].split('<lcm_enable>:')[0]
    refs=[]
    last=None
    for line in body.splitlines():
        ref=re.search(r'R_AARCH64_ADD_ABS_LO12_NC\s+\.rodata\+0x([0-9a-f]+)',line)
        if ref: last=int(ref[1],16)
        if re.search(r'R_AARCH64_CALL26\s+mipi_dsi_(generic_write|dcs_write_buffer)',line):
            refs.append(last)
    offsets=[]
    packets=[]
    for off,size in re.findall(r'^([0-9a-f]+) ([0-9a-f]+) r lcm_panel_init\.d(?:\.\d+)?$',sym,re.M):
        a,n=int(off,16),int(size,16)
        if n<=0 or a+n>len(ro): raise ValueError('bad symbol')
        offsets.append(a)
        packets.append(ro[a:a+n])
    if refs!=offsets: raise ValueError((len(refs),len(offsets)))
    print("PASS: factory call site order")
    mode=struct.unpack_from('<I10H',data,0xf088)
    print('factory',len(packets),digest(packets),mode)
    ours=commands()
    print('candidate',len(ours),digest(ours))
    print('different indexes',[i for i,(a,b) in enumerate(zip(packets,ours)) if a!=b])
    if packets!=ours: raise ValueError('sequence mismatch')
if __name__=='__main__': factory(Path(sys.argv[1]))
