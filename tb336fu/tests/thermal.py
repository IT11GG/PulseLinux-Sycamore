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
class Replay(unittest.TestCase):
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
