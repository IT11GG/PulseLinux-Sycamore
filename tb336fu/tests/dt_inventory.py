#!/usr/bin/env python3
"""Inspect the merged board tree, including inherited providers."""
import sys, libfdt, struct
from pathlib import Path
raw=Path(sys.argv[1]).read_bytes()
dt=libfdt.Fdt(raw)
nodes={}
def visit(o,path):
    props=nodes.setdefault(path,{})
    i=dt.first_property_offset(o,quiet=(libfdt.NOTFOUND,))
    while i>=0:
        prop=dt.get_property_by_offset(i)
        props[prop.name]=bytes(prop)
        i=dt.next_property_offset(i,quiet=(libfdt.NOTFOUND,))
    i=dt.first_subnode(o,quiet=(libfdt.NOTFOUND,))
    while i>=0:
        visit(i,path+'/'+dt.get_name(i))
        i=dt.next_subnode(i,quiet=(libfdt.NOTFOUND,))
visit(0,'')
out=Path(sys.argv[2])
out.mkdir(exist_ok=True)
def cells(b):
    return struct.unpack('>'+str(len(b)//4)+'I',b)
handles={cells(d['phandle'])[0]:p for p,d in nodes.items() if 'phandle' in d}
active={}
widths={'clocks':'clock','assigned-clocks':'clock','assigned-clock-parents':'clock',
        'power-domains':'power-domain','iommus':'iommu','dmas':'dma','resets':'reset',
        'phys':'phy','interconnects':'interconnect','thermal-sensors':'thermal-sensor'}
refs={'mediatek,smi','mediatek,larbs','mediatek,larb','mediatek,infracfg',
      'mediatek,apmixedsys','mediatek,mmsys','interrupt-parent','cpu-idle-states',
      'operating-points-v2','remote-endpoint','memory-region','nvmem-cells'}
bad=[]
with (out/'nodes.tsv').open('w') as f, (out/'active.tsv').open('w') as a:
    for file in (f,a):
        print('path\tstatus\teffective\tcompatible',file=file)
    for p,d in nodes.items():
        state=d.get('status',b'absent').rstrip(b'\0').decode()
        active[p]=state in ('absent','okay','ok') and active.get(p.rsplit('/',1)[0],True)
        compat=d.get('compatible',b'').rstrip(b'\0').replace(b'\0',b',').decode()
        row=(p or '/',state,int(active[p]),compat or '-')
        print(*row,sep='\t',file=f)
        if active[p]:
            print(*row,sep='\t',file=a)
with (out/'edges.tsv').open('w') as f:
    print('consumer\tproperty\tprovider\targuments\tconsumer_active\tprovider_active',file=f)
    for p,d in nodes.items():
        for key,b in d.items():
            if key not in widths and key not in refs and not key.endswith('-supply'):
                continue
            arr=cells(b)
            while arr:
                ph,*arr=arr
                if not ph:
                    if key not in ('assigned-clocks','assigned-clock-parents'):
                        bad.append((p,key,'null'))
                    continue
                provider=handles[ph]
                n=cells(nodes[provider]['#'+widths[key]+'-cells'])[0] if key in widths else 0
                if n>len(arr): raise ValueError((p,key,'truncated'))
                print(p,key,provider,arr[:n],int(active[p]),int(active[provider]),sep='\t',file=f)
                if active[p] and not active[provider]: bad.append((p,key,provider))
                arr=arr[n:]
required='''clock-controller@13fbf000 gpu@13000000 syscon@14000000 mutex@14001000
ovl@14002000 ovl@14004000 rdma@14006000 c3d@14008000 color@14009000 ccorr@1400a000
aal@1400d000 gamma@1400e000 postmask@1400f000 dither@14010000 dsc@14015000
dsi@14017000 dsi-phy@11e50000 smi@14021000 smi@14022000 syscon@1c001000/power-controller
clock-controller@1e800000 smi@1e801000 iommu@1e802000 clock-controller@1f000000'''
for name in required.split():
    p='/soc/'+name
    if nodes[p].get('status')!=b'disabled\0': bad.append((p,'not disabled'))
for p in active:
    if p.startswith('/soc/') and active[p] and '@' in p:
        addr=p.split('@',1)[1].split('/')[0]
        if 0x14000000<=int(addr,16)<0x14100000:
            bad.append((p,'display'))
print(len(nodes),'nodes',sum(active.values()),'available',len(handles),'phandles')
if bad: raise SystemExit(str(bad))
# Require review of any availability or compatible change, including new providers.
approved=Path(__file__).resolve().parents[1]/'hardware/allowed-active.tsv'
if sorted((out/'active.tsv').read_text().splitlines()) != sorted(approved.read_text().splitlines()):
    raise SystemExit('DT availability differs from reviewed profile')
