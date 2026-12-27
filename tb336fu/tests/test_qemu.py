import sys
import unittest
from qemu import run

guest = r'''
import re,sys,time,signal
mode=sys.argv[1]
boot="""Linux version 7.4-tb336fu-virt+ test
# pulse-sycamore: pass:6 fail:0 skip:0 total:6
ok 1 pulse-sycamore
Run /init as init process
PULSE_PID1=1
PULSE_MEMORY
PULSE_DT
linux,dummy-virt
PULSE_DEVICES
PULSE_LOG
PULSE_SHELL_READY"""
if mode=='hang':
    signal.signal(signal.SIGTERM,signal.SIG_IGN)
    time.sleep(10)
if mode=='panic': print('Kernel panic')
if mode=='kunit': print('not ok 1 pulse-sycamore')
if mode=='joined': boot=boot.replace('\n',' ')
if mode=='pid': boot=boot.replace('PID1=1','PID1=12')
if mode=='init': boot=boot.replace('Run /init','Missing')
print(boot,flush=True)
if mode in ('pid','init','early'): sys.exit(0)
cmd=input()
if mode=='echo': print(cmd); sys.exit(0)
a,b=re.findall('[0-9a-f]{16}',cmd)
if mode!='probe': print('PROBE_aarch64')
print('proc /proc proc ro 0 0\nsysfs /sys sysfs ro 0 0',flush=True)
if mode=='missing': sys.exit(0)
if mode=='stall': time.sleep(10)
if mode=='wrong': a='wrong'
print('DONE_'+a+b+'_23',end='' if mode=='partial' else '\n',flush=True)
if mode in ('pass','panic','kunit'): time.sleep(10)
'''
class Harness(unittest.TestCase):
    def test_success(self):
        run([sys.executable,'-u','-c',guest,'pass'],3)
    def test_refuse(self):
        for case in 'joined early panic kunit pid init echo probe missing wrong partial hang stall'.split():
            with self.subTest(case=case), self.assertRaises((RuntimeError,BrokenPipeError)):
                run([sys.executable,'-u','-c',guest,case],.5)
if __name__=='__main__': unittest.main(verbosity=2)
