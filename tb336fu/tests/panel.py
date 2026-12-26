#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from panel import commands,digest,src
def verify(seq):
    if len(seq)!=68 or any(not 1<=len(msg)<=255 for msg in seq): raise ValueError('size')
    if seq[3]!=b'\x11' or seq[-1]!=b'\x29': raise ValueError('wake order')
    if digest(seq)!='82a498ddecba67ef44cf0109f647d426dd433f9c56c5a4e2ed05d767fc03ff74':
        raise ValueError('BOE packet mismatch')
class Panel(unittest.TestCase):
    def test_factory(self):
        verify(commands())
        source=src.read_text()
        desc=source.split('boe_tb336fu_desc = {')[1].split('};')[0]
        for token in ['.init = boe_sycamore_init', 'NO_EOT_PACKET', 'reset_settle_ms = 51', 'reset_pulse_ms = 5', 'off_wait_ms = 50']:
            self.assertIn(token,desc)
    def test_faults(self):
        seq=commands()
        for bad in [seq[:-1],seq[::-1],[b'']+seq[1:],[bytes([seq[0][0]^1])+seq[0][1:]]+seq[1:]]:
            self.assertRaises(ValueError,verify,bad)
if __name__=='__main__': unittest.main(verbosity=2)
