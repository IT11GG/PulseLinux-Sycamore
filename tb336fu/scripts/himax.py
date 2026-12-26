#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Check the donor's partition format on a local, extracted vendor directory."""
import struct,sys,hashlib,unittest
from pathlib import Path
def require(ok):
    if not ok: raise ValueError('invalid Himax partition map')
def validate(data):
    require(len(data)>=1024)
    table=next((struct.unpack_from('<I',data,i+4)[0] for i in range(0,1024,16)
                if data[i:i+4]==b'\0\x0a\0\0'),0)
    require(0<table<=len(data)-13)
    count=data[table+12]
    require(count>=2 and table+16*count<=len(data))
    blocks=[]
    for i in range(count):
        addr,size,pos=struct.unpack_from('<III',data,table+i*16)
        pad=addr%4 if i else 0
        require(size>0 and pad<=pos and pos+size<=len(data) and addr+size<=2**32)
        if i==0: require(size<=131072 and size%4==0)
        else: blocks.append((addr-pad,addr+size))
    require(max(b for a,b in blocks)-min(a for a,b in blocks)<=65536)
    return count
class Format(unittest.TestCase):
    def test_layout(self):
        data=bytearray(1200)
        struct.pack_into('<II',data,0,0xa00,1024)
        struct.pack_into('<IIIB',data,1024,0,4,1100,2)
        struct.pack_into('<III',data,1040,4,4,1104)
        self.assertEqual(validate(data),2)
        for i in [0,1000,1030,1055,1107]: self.assertRaises(ValueError,validate,data[:i])
        for offset,bad in [(4,0),(1028,3),(1036,1),(1040,0xffffffff),(1048,1199)]:
            x=data.copy()
            struct.pack_into('<I',x,offset,bad)
            self.assertRaises(ValueError,validate,x)

def verify(data,expected,build):
    if build!='TB336FU_ROW_OPEN_USER_M1317.3_W_ZUI_17.5.10.321_ST_260804':
        raise ValueError('unsupported source build')
    if hashlib.sha256(data).hexdigest()!=expected.lower():
        raise ValueError('source digest mismatch')
    return validate(data)
class Integrity(unittest.TestCase):
    def test_wrong_origin(self):
        for build,sha in [('unknown',''),('TB336FU_ROW_OPEN_USER_M1317.3_W_ZUI_17.5.10.321_ST_260804','0'*64)]:
            self.assertRaises(ValueError,verify,b'data',sha,build)
if __name__=='__main__':
    if sys.argv[1:]==['--test']: unittest.main(argv=sys.argv[:1])
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument('vendor',type=Path)
    p.add_argument('--out',type=Path)
    p.add_argument('--build')
    p.add_argument('--sha256')
    a=p.parse_args()
    root=a.vendor.resolve(strict=True)
    fw=root/'firmware/himax_boe_fw.bin'
    require(fw.resolve(strict=True).is_relative_to(root) and fw.is_file())
    data=fw.read_bytes()
    print('partition count',validate(data),'sha256',hashlib.sha256(data).hexdigest())
    if a.out or a.sha256 or a.build:
        if not (a.sha256 and a.build): p.error('trusted --sha256 and --build both required')
        verify(data,a.sha256,a.build)
    if a.out:
        target=a.out.resolve(strict=True)
        require(not target.is_relative_to(Path(__file__).resolve().parents[2]))
        with (target/fw.name).open('xb') as f: f.write(data)
    print('Runtime firmware/controller pairing NOT VERIFIED')
