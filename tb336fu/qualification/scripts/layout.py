"""Offline only. No user-supplied evidence can promote a range to trusted."""
import hashlib
import json
import struct
import sys
from pathlib import Path

M = 1 << 20
LIMIT = 1 << 48
NAMES = ('kernel', 'dtb', 'initramfs', 'loader')
# Empty pending independent, per-boot evidence. Endpoints are exclusive.
BANKS, FREE, RESERVED = (), (), ()


def require(ok, why):
    if not ok:
        raise ValueError(why)


def inspect(image, dtb, ram):
    for name, path in zip(NAMES, (image, dtb, ram)):
        data = Path(path).read_bytes()
        print(name, len(data), hashlib.sha256(data).hexdigest())
        if name == 'kernel':
            require(data[56:60] == b'ARM\x64', 'arm64 magic')
            offset, runtime = struct.unpack_from('<QQ', data, 8)
            require(runtime > 0, 'unknown image_size')
            print('text_offset', offset, 'image_size', runtime, 'reserve_min', max(runtime,len(data)))
        elif name == 'dtb':
            magic, size = struct.unpack_from('>II', data)
            require(magic == 0xd00dfeed and 40 <= size <= len(data) <= 2*M, 'FDT')
            print('FDT totalsize', size)
    print('loader absent, relocation/stack/heap and decompression workspace unknown')


def check(plan, banks, free, reserved, minima, offset):
    require(type(plan) is dict and set(plan) == set(NAMES), 'exactly four payloads')
    require(type(offset) is int and 0 <= offset < LIMIT, 'offset')
    for group in (banks, free, reserved):
        for a,b in group:
            require(type(a) is type(b) is int and 0 <= a < b <= LIMIT,'bad map')
    used = list(reserved)
    for name in NAMES:
        pair = plan[name]
        require(type(pair) is list and len(pair)==2,'expected [start,capacity]')
        start, size = pair
        require(type(start) is type(size) is int and 0 <= start < LIMIT and
                0 < size <= LIMIT-start,'invalid extent')
        end = start+size
        require(all(any(a <= start and end <= b for a,b in group)
                    for group in (banks,free)), 'unconfirmed '+name)
        require(type(minima.get(name)) is int and 0 < minima[name] <= size,'capacity '+name)
        require(all(end <= a or start >= b for a,b in used),'overlap '+name)
        require(start % 8 == 0,'alignment')
        if name == 'kernel':
            require(start >= offset and (start-offset) % (2*M) == 0,'kernel alignment')
        if name == 'dtb':
            require(size <= 2*M,'dtb limit')
        used.append((start,end))
    kernel,_,ram,_ = used[-4:]
    low = min(kernel[0],ram[0])
    require(max(kernel[1],ram[1]) <= (low//(1024*M))*1024*M + 32*1024*M,'initrd window')


def unique(entries):
    require(len(entries)==len(dict(entries)),'duplicate key')
    return dict(entries)


def physical(plan):
    # Missing minima or offset also fail closed if ranges are added later.
    check(plan,BANKS,FREE,RESERVED,{},0)


if __name__ == '__main__':
    try:
        if len(sys.argv)==5 and sys.argv[1]=='inspect':
            inspect(*sys.argv[2:])
        elif len(sys.argv)==2:
            physical(json.loads(Path(sys.argv[1]).read_text(),object_pairs_hook=unique))
        else:
            raise ValueError('layout.py proposal.json OR layout.py inspect Image DTB initramfs')
    except (ValueError, OSError, struct.error) as exc:
        sys.exit('REJECT '+str(exc))
