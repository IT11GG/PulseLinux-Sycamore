#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Offline replay. No sensor access, actuator or implied HW equivalence."""
import json,unittest
from pathlib import Path
stock=json.loads((Path(__file__).resolve().parents[1]/'hardware/stock.json').read_text())
def replay(zone,mc,previous=False):
    # The only two thermal policies whose source, units and purpose are known.
    if type(mc) is not int or not -(1<<31)<=mc<1<<31:
        raise ValueError('missing or invalid telemetry')
    if zone not in ('soc_max','gpu2'): raise ValueError('unqualified zone')
    trips=[v for k,v in stock['trips'].items() if k.startswith('/thermal-zones/'+zone+'/trips/')]
    if len(trips)!=1: raise ValueError('ambiguous policy')
    kind,limit,hyst=trips[0]
    if kind=='critical' and previous: return kind
    return kind if mc>=limit-(hyst if previous else 0) else 'below trip'
def classify(readings,bounds,stale,previous='UNQUALIFIED'):
    if previous not in ('THROTTLE','UNQUALIFIED') or type(stale) is not set or stale:
        return 'STOP'
    if type(readings) is not dict or type(bounds) is not dict:
        return 'STOP'
    # Offline refusal policy. No fallback temperature on telemetry faults.
    for name in stock['zones']:
        if name in stale or name not in bounds or name not in readings:
            return 'STOP'
        if type(bounds[name]) not in (list,tuple) or len(bounds[name])!=2: return 'STOP'
        lo,hi=bounds[name]
        val=readings[name]
        if any(type(x) is not int for x in (lo,hi,val)) or not -(1<<31)<=lo<hi<(1<<31) or not lo<=val<=hi:
            return 'STOP'
    if replay('soc_max',readings['soc_max'])=='critical': return 'STOP'
    if replay('gpu2',readings['gpu2'],previous=='THROTTLE')=='passive': return 'THROTTLE'
    return 'UNQUALIFIED'  # No calibrated battery guard or tested shutdown.

class Replay(unittest.TestCase):
    def test_all_sources(self):
        sources=stock['zones']
        self.assertEqual(len(sources),33)
        self.assertEqual(sorted(ch[0] for path,ch in sources.values() if 'lvts@' in path),list(range(19)))
        self.assertEqual(sorted(ch[0] for path,ch in sources.values() if path=='/mt6377-temp'),list(range(4)))
        self.assertEqual(sum(path.startswith('/thermal-ntc') for path,ch in sources.values()),9)
        # Synthetic values and validity bounds, never board policy.
        values=dict.fromkeys(sources,25000)
        bounds=dict.fromkeys(sources,(-50000,150000))
        self.assertEqual(classify(values,bounds,set()),'UNQUALIFIED')
        self.assertEqual(classify(dict(values,gpu2=85000),bounds,set()),'THROTTLE')
        self.assertEqual(classify(dict(values,soc_max=113500),bounds,set()),'STOP')
        for name in sources:
            self.assertEqual(classify(values,bounds,{name}),'STOP')
            v=values.copy()
            del v[name]
            self.assertEqual(classify(v,bounds,set()),'STOP')
            for bad in [None,False,999999,-999999]:
                v[name]=bad
                self.assertEqual(classify(v,bounds,set()),'STOP')
    def test_transitions(self):
        values=dict.fromkeys(stock['zones'],25000)
        bounds=dict.fromkeys(values,(-50000,150000))
        state='UNQUALIFIED'
        for mc,expect in [(85000,'THROTTLE'),(83000,'THROTTLE'),(82999,'UNQUALIFIED'),
                          (84999,'UNQUALIFIED'),(None,'STOP'),(25000,'STOP')]:
            state=classify(dict(values,gpu2=mc),bounds,set(),state)
            self.assertEqual(state,expect)
        for bad in [None,(),[0],(3,2),(0,1<<32),(False,99999)]:
            self.assertEqual(classify(values,dict(bounds,gpu2=bad),set()),'STOP')
        for bad in [None,[],{'gpu2'},{'unknown'}]:
            self.assertEqual(classify(values,bounds,bad),'STOP')
    def test_gpu(self):
        self.assertEqual(replay('gpu2',84999),'below trip')
        self.assertEqual(replay('gpu2',85000),'passive')
        self.assertEqual(replay('gpu2',83001,True),'passive')
        self.assertEqual(replay('gpu2',82999,True),'below trip')
    def test_soc(self):
        self.assertEqual(replay('soc_max',113499),'below trip')
        self.assertEqual(replay('soc_max',113500),'critical')
        self.assertEqual(replay('soc_max',0,True),'critical')
    def test_invalid(self):
        for invalid in [None,True,'90',float('nan'),1<<32]:
            self.assertRaises(ValueError,replay,'gpu2',invalid)
        for name in ['gpu1','battery','pmic','cpu_big1']:
            self.assertRaises(ValueError,replay,name,85000)
if __name__=='__main__': unittest.main(verbosity=2)
