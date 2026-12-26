#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Read only zone counters and page size from one authorized TB336FU."""
import subprocess,re,json
def shell(*cmd):
    return subprocess.check_output(['adb','shell',*cmd],text=True).strip()
if __name__=='__main__':
    if shell('getprop','ro.product.model')!='TB336FU': raise SystemExit('wrong board')
    out={'page_size':int(shell('getconf','PAGE_SIZE')),'zones':{}}
    for line in shell('cat','/proc/zoneinfo').splitlines():
        head=re.match(r'^Node (\d+), zone\s+(\w+)',line)
        if head:
            if head[1]!='0' or head[2] in out['zones']: raise ValueError('unexpected topology')
            row=out['zones'][head[2]]={}
        match=re.fullmatch(r'\s+(present|managed|spanned|cma|start_pfn):?\s+(\d+)\s*',line)
        if match: row[match[1]]=int(match[2])
    print(json.dumps(out,indent=2))
