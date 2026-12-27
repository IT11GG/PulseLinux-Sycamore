"""Pass the tb336fu directory from either audited revision."""
from pathlib import Path
import sys,struct,importlib.util
def load(path):
    spec=importlib.util.spec_from_file_location(Path(path).stem,Path(sys.argv[1])/path)
    m=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m
m=load('tests/memory.py')
t=load('tests/thermal.py')
h=load('scripts/himax.py')
def probe(label,fn,*args):
    try: print(label,fn(*args))
    except (TypeError,ValueError) as e: print(label,type(e).__name__,str(e))
for record in [[2**48,4096],[4096,4096,4096,64]]:
    probe('PL08 '+str(record),m.validate,dict(m.actual,verified_banks=[record],reserved=[],usable=[record],unknown=[],runtime_map_verified=True))
vals=dict.fromkeys(t.stock['zones'],25000)
bounds=dict.fromkeys(vals,(-50000,150000))
for pair in [None,[],[1],[1,2,3],'ab',(-2**40,2**40)]:
    probe('PL09 '+str(pair),t.classify,vals,dict(bounds,soc_max=pair),set())
b=bytearray(1200)
struct.pack_into('<II',b,0,0xa00,1024)
for i in range(3):
    struct.pack_into('<IIIB',b,1024+i*16,0 if i==0 else 8,4,1100+i*4,3)
probe('PL10 duplicate [8,12)',h.validate,b)
if Path(sys.argv[1]).resolve()==Path(__file__).resolve().parents[1]:
    for record in [[2**48,4096],[4096,4096,4096,64]]:
        try:
            m.validate(dict(m.actual,verified_banks=[record],reserved=[],usable=[record],unknown=[],runtime_map_verified=True))
        except ValueError: pass
        else: raise ValueError('PL-08')
    for pair in [None,[],[1],[1,2,3],'ab',(-2**40,2**40)]:
        if t.classify(vals,dict(bounds,soc_max=pair),set())!='STOP':
            raise ValueError('PL-09')
    try: h.validate(b)
    except ValueError: pass
    else: raise ValueError('PL-10')
