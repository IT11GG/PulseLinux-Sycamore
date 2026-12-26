#!/usr/bin/env python3
"""Preserve every instance. A zero count is not a security guarantee."""
from collections import Counter
from pathlib import Path
import csv,sys,re
flags={'array-bounds':'array bounds','null-pointer-subtraction':'pointer arithmetic',
       'cast-function-type-strict':'type conversion','format':'type conversion',
       'uninitialized':'uninitialized','integer-overflow':'integer overflow',
       'fortify-source':'buffer overflow','dangling':'pointer lifetime'}
base,after,output=sys.argv[1:]
with open(output,'w',newline='') as out:
    w=csv.writer(out)
    w.writerow(['build','location','category','diagnostic','text'])
    for phase,path in [('before',base),('after',after)]:
        counts=Counter()
        for line in Path(path).read_text().splitlines():
            if 'warning:' not in line: continue
            loc,msg=line.split('warning:',1)
            key=re.search(r'\[-W([^\]]+)\]',msg)
            key=key[1] if key else 'other'
            counts[key]+=1
            w.writerow([phase,loc,flags.get(key,'other'),key,msg])
        print(phase,sum(counts.values()),dict(counts))
        if phase=='after' and (counts['array-bounds'] or counts['null-pointer-subtraction']):
            raise SystemExit('regression')
