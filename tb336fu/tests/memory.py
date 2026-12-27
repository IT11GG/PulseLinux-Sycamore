#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Half-open address intervals. No gap in a map is presumed usable."""
import json,sys,unittest
from pathlib import Path
root=Path(__file__).resolve().parents[1]/'hardware'
stock=json.loads((root/'stock.json').read_text())
actual=json.loads((root/'memory.json').read_text())
def check(ok,reason):
    if not ok: raise ValueError(reason)
def span(start,size,align=4096,bits=48):
    check(all(type(n) is int for n in (start,size,align,bits)), 'non-integer')
    check(0<bits<=48 and start>=0 and size>0 and start+size<=1<<bits,'address range')
    check(4096<=align<=1<<bits and not align&(align-1) and start%align==0 and size%4096==0,'alignment')
    return start,start+size
def disjoint(items):
    ranges=sorted(items)
    for a,b in zip(ranges,ranges[1:]): check(a[1]<=b[0],'overlap')
def validate(m):
    check(type(m) is dict,'map')
    for key in ('verified_banks','usable','reserved','unknown'):
        check(type(m.get(key)) is list,key)
        if key!='unknown':
            check(all(type(r) is list and len(r)==2 for r in m[key]),'record')
    check(type(m.get('runtime_map_verified')) is bool,'verification')
    banks=[span(*b) for b in m['verified_banks']]
    disjoint(banks)
    zones=[]
    for group in ('reserved','usable'):
        for record in m[group]:
            lo,hi=span(*record)
            check(any(a<=lo and hi<=b for a,b in banks),'outside bank')
            zones.append((lo,hi))
    disjoint(zones)
    if m['usable']:
        check(m['reserved'] and sum(b-a for a,b in zones)==sum(b-a for a,b in banks),
              'missing carveouts or gaps')
        check(m['runtime_map_verified'] is True and not m['unknown'],'incomplete map')
    return bool(m['usable'])
def dynamic(d):
    span(0,d['size'],d['align'])
    if d['window']:
        lo,hi=span(*d['window'])
        check((lo+d['align']-1)//d['align']*d['align']+d['size']<=hi,'allocation window')
    check(not (d['no_map'] and d['reusable']),'incompatible flags')
class Memory(unittest.TestCase):
    def test_bounds(self):
        for r in [(-4096,4096),(0,0),(1,4096),(4096,1),(0,4096,0),(0,4096,12288),
                  (2**64-4096,8192),(2**34,4096,4096,34),(True,4096)]:
            self.assertRaises(ValueError,span,*r)
        self.assertEqual(span(2**48-4096,4096)[1],2**48)
    def test_collision(self):
        m=dict(actual,verified_banks=[[0,16384]],reserved=[[0,8192]],unknown=[],runtime_map_verified=True)
        for ranges in ([[4096,8192]],[[8192,12288]],[[8192,8192],[12288,4096]]):
            self.assertRaises(ValueError,validate,dict(m,usable=ranges))
        self.assertTrue(validate(dict(m,usable=[[8192,8192]])))
        self.assertRaises(ValueError,validate,dict(m,verified_banks=[[0,8192],[4096,4096]]))
    def test_closed(self):
        self.assertFalse(validate(actual))
        self.assertRaises(ValueError,validate,dict(actual,verified_banks=[[0,4096]],usable=[[0,4096]]))
    def test_stock(self):
        lo,hi=span(*stock['static_memory'])
        self.assertGreater(actual['MemTotal_KiB']*1024,hi-lo)
        self.assertEqual(len(stock['dynamic']),5)
        for d in stock['dynamic'].values(): dynamic(d)
        d=next(iter(stock['dynamic'].values()))
        self.assertRaises(ValueError,dynamic,dict(d,window=[0,4096]))

def layout(model,images):
    # No trusted live LK/TEE map in this release. JSON cannot attest itself.
    validate(model)
    raise ValueError('BLOCKED: runtime reservations and payload extents unauthenticated')

def synthetic_layout(model,images,required):
    check(validate(model),'no verified RAM')
    windows=[span(*b) for b in model['usable']]
    occupied=[]
    check(type(images) is dict and type(required) is dict and set(required)==set(images),'sizes')
    check(set(images)=={'kernel','initramfs','dtb'},'incomplete payload')
    for name,record in images.items():
        check(type(record) is list and len(record)==2,'use [base, reserved size] in bytes')
        a,b=span(*record,align=2097152 if name=='kernel' else 4096,bits=48)
        size=required[name]
        check(type(size) is int and 0<size<=b-a,'payload does not fit')
        check(name!='dtb' or size<=2**21,'oversize dtb')
        check(any(lo<=a and b<=hi for lo,hi in windows),'outside approved interval')
        occupied.append((a,b))
    disjoint(occupied)
    return True

class Runtime(unittest.TestCase):
    def test_inventory(self):
        r=json.loads((root/'runtime.json').read_text())
        self.assertEqual(r['block_indices'],list(range(8,72)))
        self.assertEqual(sorted(int(n.split('-')[1]) for n in r['mblocks']),list(range(1,32)))
        self.assertTrue(all('reg' in fields for fields in r['mblocks'].values()))
        self.assertFalse(actual['runtime_map_verified'])
        self.assertRaises(ValueError,layout,actual,{})
    def test_synthetic_only(self):
        m=dict(verified_banks=[[0,2**25]],unknown=[],runtime_map_verified=True,
               usable=[[0,2**24]],reserved=[[2**24,2**24]])
        images=dict(kernel=[0,2**21],initramfs=[2**21,4096],dtb=[2**22,4096])
        sizes=dict(kernel=2**21,initramfs=4096,dtb=4096)
        self.assertTrue(synthetic_layout(m,images,sizes))
        self.assertRaises(ValueError,layout,m,images)
        for key in sizes:
            for v in [0,-1,None,False,1.5,sizes[key]+1]:
                self.assertRaises(ValueError,synthetic_layout,m,images,dict(sizes,**{key:v}))
        for r in [[],[[0,4096,4096,64]],[[2**48,4096]],[[2**48-4096,8192]],
                  [[2**24,4096]],[[True,4096]],['xx'],None]:
            self.assertRaises(ValueError,validate,dict(m,reserved=r))
        for k,v in [('kernel',[4096,4096]),('dtb',[2**21,4096]),('initramfs',[2**24,4096])]:
            self.assertRaises(ValueError,synthetic_layout,m,dict(images,**{k:v}),sizes)
        self.assertRaises(ValueError,synthetic_layout,dict(m,unknown=['TEE']),images,sizes)


def zone_spans(data):
    ps=data['page_size']
    check(ps==4096,'page size')
    regions=[]
    for z in data['zones'].values():
        check(all(type(n) is int for n in z.values()),'bad zone value')
        check(0<=z['cma']<=z['managed']<=z['present']==z['spanned'],'holes or counters')
        if not z['spanned']: continue
        regions.append(span(z['start_pfn']*ps,z['spanned']*ps,bits=48))
    disjoint(regions)
    for key,field in [('MemTotal_KiB','managed'),('CmaTotal_KiB','cma')]:
        check(sum(z[field] for z in data['zones'].values())*ps==actual[key]*1024,'counter mismatch')
    return regions

class Zones(unittest.TestCase):
    def test_readback(self):
        data=json.loads((root/'zones.json').read_text())
        self.assertEqual(zone_spans(data),[(0x40000000,0x100000000),(0x100000000,0x240000000)])
        self.assertEqual([z['cma']*4096//2**20 for z in data['zones'].values()],[16,448,0])
        self.assertFalse(actual['usable'])
        for key,value in [('start_pfn',262144),('cma',0),('managed',0),('present',1)]:
            m=json.loads((root/'zones.json').read_text())
            m['zones']['Normal'][key]=value
            self.assertRaises(ValueError,zone_spans,m)

if __name__=='__main__':
    if len(sys.argv)>1:
        try: layout(json.loads(Path(sys.argv[1]).read_text()),{})
        except ValueError as e: sys.exit(str(e))
    else:
        print('NO BOOT: zero verified usable regions. Unplaced:',actual['unknown'])
        unittest.main(verbosity=2)
