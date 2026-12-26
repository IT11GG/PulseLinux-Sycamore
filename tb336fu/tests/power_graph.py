#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
import json,sys,unittest
from pathlib import Path
stock=json.loads((Path(__file__).resolve().parents[1]/'hardware/stock.json').read_text())
links={'/soc/gpufreq','/soc/fhctl@1000ce00','/soc/gpufreq_wrapper','/soc/ged',
       '/trusty/trusty-irq','/trusty/trusty-virtio','/trusty/tz-system'}
def graph(rails,supplies):
    unknown=[]
    edges={}
    for key,(name,lo,hi,boot,always) in rails.items():
        if not name or type(boot)!=bool or type(always)!=bool: raise ValueError(key)
        if (lo,hi) in [(None,None),(0,0)]: unknown.append(key)
        elif type(lo)!=int or type(hi)!=int or not 0<lo<=hi: raise ValueError(key)
        if 'mt6319@3/' in key and (name not in ['3_vbuck1','3_vbuck3','3_vbuck4'] or
            (lo,hi)!=(300000,1193750)): raise ValueError(key)
    for ref,dest in supplies.items():
        node,prop=ref.rsplit(':',1)
        if dest not in rails and dest not in links: raise ValueError('missing '+dest)
        edges.setdefault(node,[]).append(dest)
    done=set()
    def visit(node,path):
        if node in path: raise ValueError('cycle '+node)
        if node in done: return
        for next_node in edges.get(node,[]): visit(next_node,path|{node})
        done.add(node)
    for key in edges: visit(key,set())
    return unknown
class TestGraph(unittest.TestCase):
    def test_board(self):
        r,s=stock['rails'],stock['supplies']
        bad=graph(r,s)
        self.assertEqual((len(r),len(s),sum(x in r for x in s.values())),(60,60,53))
        self.assertEqual((sum(v[3] for v in r.values()),sum(v[4] for v in r.values())),(0,20))
        self.assertEqual(len(bad),4)
        print('BLOCKED: missing or zero voltage constraints',bad)
    def test_errors(self):
        rail=['rail',1,2,False,False]
        r={'a':rail,'b':rail}
        self.assertRaises(ValueError,graph,r,{'a:input-supply':'b','b:input-supply':'a'})
        self.assertRaises(ValueError,graph,r,{'a:input-supply':'c'})
        for span in [(-1,1),(1,0),(1,None),(2,1)]:
            self.assertRaises(ValueError,graph,{'a':['rail',*span,False,False]}, {})
def render():
    r,s=stock['rails'],stock['supplies']
    bad=graph(r,s)
    print('digraph supplies { rankdir=LR; node [fontname="sans",shape=box];')
    for k,(n,a,b,boot,always) in r.items():
        label=n+(' always-on' if always else '')+(' UNKNOWN' if k in bad else f' {a}..{b} uV')
        print(json.dumps(k),'[label='+json.dumps(label)+',color='+('red' if k in bad else 'darkgreen')+'];')
    for k,v in s.items():
        consumer,prop=k.rsplit(':',1)
        print(json.dumps(consumer),'->',json.dumps(v),'[label='+json.dumps(prop)+',style='+('solid' if v in r else 'dashed')+'];')
    print('}')
if __name__=='__main__':
    if sys.argv[1:]==['--dot']: render()
    else: unittest.main(verbosity=2)
