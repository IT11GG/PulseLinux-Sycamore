#!/usr/bin/env python3
"""Extract numeric board facts only from the merged .321 DTB. Requires pylibfdt."""
import hashlib,json,sys,libfdt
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
def num(x): return int.from_bytes(x,'big')
def txt(x): return x.rstrip(b'\0').decode()
def cells(x):
    assert not len(x)%4
    return [num(x[i:i+4]) for i in range(0,len(x),4)]
def pairs(x):
    assert len(x)%8==0
    return [num(x[i:i+8]) for i in range(0,len(x),8)]
ph={num(v['phandle']):k for k,v in nodes.items() if 'phandle' in v}
result={'sha256':hashlib.sha256(raw).hexdigest(),'static_memory':pairs(nodes['/memory']['reg']),
        'memreserve':[dt.get_mem_rsv(i) for i in range(dt.num_mem_rsv())],
        'dynamic':{},'rails':{},'supplies':{},'zones':{},'trips':{},'gpu_hz_uv':{},'dma_bits':{},'signals':{}}
for k,v in nodes.items():
    if k.startswith('/reserved-memory/'):
        assert 'reg' not in v
        result['dynamic'][k.split('/')[-1]]={'size':num(v['size']),'align':num(v['alignment']),
        'window':pairs(v.get('alloc-ranges',b'')),'no_map':'no-map' in v,'reusable':'reusable' in v}
    if 'regulator-name' in v:
        result['rails'][k]=[txt(v['regulator-name']),*[num(v[q]) if q in v else None for q in ('regulator-min-microvolt','regulator-max-microvolt')],'regulator-boot-on' in v,'regulator-always-on' in v]
    for name,x in v.items():
        if name.endswith('-supply') and len(x)==4:
            result['supplies'][k+':'+name]=ph.get(num(x),'unresolved')
    if k.startswith('/thermal-zones/') and 'thermal-sensors' in v:
        sensor,*args=cells(v['thermal-sensors'])
        result['zones'][k.split('/')[-1]]=[ph.get(sensor),args]
    if '/trips/' in k and 'temperature' in v:
        result['trips'][k]=[txt(v['type']),num(v['temperature']),num(v['hysteresis'])]
    if k.startswith('/soc/opp-table0/') and 'opp-hz' in v:
        result['gpu_hz_uv'][str(num(v['opp-hz']))]=num(v['opp-microvolt'])
    if 'dma-mask-bit' in v: result['dma_bits'][k]=num(v['dma-mask-bit'])
    if k in ['/soc/mmc@11240000','/soc/mali@13000000','/soc/spi3@11013000/touch@0','/soc/dsi@14017000/panel1@0']:
        result['signals'][k]={n:cells(x) for n,x in v.items() if n.endswith(('gpios','-gpio','-coords')) or n in ('reg','interrupts','spi-cpha','spi-max-frequency','bus-width','max-frequency') or n.startswith('sd-uhs-')}
assert len(result['signals'])==4 and len(result['dynamic'])==5
print(json.dumps(result,indent=2,sort_keys=True))
