#!/usr/bin/env python3
"""Preserve every instance. A zero count is not a security guarantee."""
from collections import Counter
from pathlib import Path
import csv,sys,re
flags={'array-bounds':'array bounds','null-pointer-subtraction':'pointer arithmetic',
       'cast-function-type-strict':'type conversion','format':'type conversion',
       'uninitialized':'uninitialized','integer-overflow':'integer overflow',
       'fortify-source':'buffer overflow','dangling':'pointer lifetime'}
def rationale(key,msg):
    if 'overflow_field' in msg or 'overflow2_field' in msg:
        return 'BLOCKED: FORTIFY field crossing. See fortify.log and relocation evidence. No ABI change or suppression.'
    return {
        'missing-prototypes':'DEFERRED: confirm callers and exported ABI before static linkage or a shared declaration.',
        'macro-redefined':'DEFERRED: compare signedness, evaluation count and all users before replacing vendor MIN/MAX.',
        'unused-variable':'DEFERRED: conditional RSN paths share declarations. No generated access in this build.',
        'attribute-warning':'BLOCKED: system workqueue flush may stall unrelated workers. Require ownership and teardown proof.'
    }.get(key,'DEFERRED: manual review required')
base,after,output=sys.argv[1:]
with open(output,'w',newline='') as out:
    w=csv.writer(out)
    w.writerow(['build','location','category','diagnostic','text','decision'])
    for phase,path in [('before',base),('after',after)]:
        counts=Counter()
        for line in Path(path).read_text().splitlines():
            if 'warning:' not in line: continue
            loc,msg=line.split('warning:',1)
            key=re.search(r'\[-W([^\]]+)\]',msg)
            key=key[1] if key else 'other'
            counts[key]+=1
            w.writerow([phase,loc,'field bounds' if 'overflow' in msg else flags.get(key,'other'),key,msg,rationale(key,msg)])
        print(phase,sum(counts.values()),dict(counts))
        if phase=='after' and (counts['array-bounds'] or counts['null-pointer-subtraction']):
            raise SystemExit('regression')
