import capstone as c,struct,re
d=open('inspect-lk.img','rb').read()[512:512+0xe4170]
cs=c.Cs(c.CS_ARCH_ARM64,c.CS_MODE_ARM);cs.skipdata=True
def show(a,b):
 for pc,_,i,o in cs.disasm_lite(d[a:b],a):print(hex(pc),i,o)
def txt(x):return d[x:x+150].split(b'\0')[0].decode(errors='ignore')
ref={};a={}
for pc in range(0,0x98000,4):
 w=struct.unpack_from('<I',d,pc)[0]
 if w&0x9f000000==0x90000000:
  v=((w>>29)&3)+((w>>3)&0x1ffffc)
  a[w&31]=(pc,(pc&~4095)+((v-(0x200000 if v>=0x100000 else 0))<<12))
 if w&0xffc00000==0x91000000 and ((w>>5)&31) in a:
  p,x=a[(w>>5)&31];x+=(w>>10)&4095
  if pc-p<120 and 0x94000<x<len(d):ref[pc]=(w&31,x,txt(x))
 if w&0xffc00000==0x94000000:pass

import hashlib
raw=open('inspect-lk.img','rb').read()
assert hashlib.sha256(raw).hexdigest()=='d6d4a269d722c1994b4efedad34e1e953273c2a979368d288050bda7b8a3c068'
print('Capstone',c.__version__,'AArch64 LE; PC relative to first payload (+0x200 in file)')
for m in re.finditer(bytes.fromhex('88168858'),raw):
 i=m.start();print('section',hex(i),hex(struct.unpack_from('<I',raw,i+4)[0]),raw[i+8:i+40].split(b'\0')[0].decode())
calls=[]
for pc,_,i,o in cs.disasm_lite(d[:0x9ab00],0):
 if i in ('bl','b') and o=='#0x5bb8':
  hits=[s for q,(r,x,s) in ref.items() if pc-40<=q<pc and r==0]
  if hits:calls.append(hits[-1])
  else:assert pc==0x6ce8
table=[txt(x-0xffff000050f00000) for a,b,x,y in struct.iter_unpack('<IIQQ',d[0xd3b50:0xd3c58]) if y]
for key,items in [('direct',calls),('table',table)]:
 print(key,len(items),'boot registered:', 'boot' in items,'OEM names omitted')
 print(' '.join(s for s in items if not s.startswith('oem ')))
assert len(calls)==25 and len(table)==11
for p in [0x6d5c,0x723c,0x726c,0x72ac,0x4e024,0x4e050,0x4e074,0x4e12c,0x4e1b4,0x94928,0x950a4]:print(hex(p),ref[p][2].strip())
print('0x99004',txt(0xa8a05),'0x99040',txt(0xbae44))
for a,b in [(0x5bec,0x5c14),(0x6af4,0x6b10),(0x6ccc,0x6cf0),(0x6d18,0x6d2c),(0x7234,0x7254),(0x72c4,0x72d0),(0x4e014,0x4e02c),(0x98ff8,0x99028),(0x99038,0x99058),(0x947a0,0x947e8),(0x94ee0,0x94ef0),(0x955e4,0x955ec),(0x95078,0x950ac)]:show(a,b)

