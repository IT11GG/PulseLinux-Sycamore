"""Map Clang's inline fortify warnings to caller lines, without touching objects."""
import os,re,shlex,subprocess
from pathlib import Path
w=Path(os.environ['W'])
os.chdir(w/'phase2c/clean/gen4m')
for obj in sorted(Path('.').rglob('*.o')):
    if not obj.parent.parts: continue
    if b'overflow_field' not in obj.read_bytes() and b'overflow2_field' not in obj.read_bytes(): continue
    s=obj.with_name('.'+obj.name+'.cmd').read_text().splitlines()[0].split(':=',1)[1]
    args=shlex.split(s)
    if args[0]!='clang': raise ValueError(obj)
    args=[a for a in args[:args.index('-c')] if not a.startswith('-Wp,-MMD')]
    src=obj.with_suffix('.c')
    ir=subprocess.check_output([*args,'-gline-tables-only','-S','-emit-llvm','-o','-',src],text=True)
    loc=dict(re.findall(r'^!(\d+) = (.*)$',ir,re.M))
    for name,key in re.findall(r'call void @(__\w+overflow\w*_field)\(.*?!dbg !(\d+)',ir):
        while True:
            caller=re.search(r'inlinedAt: !(\d+)',loc[key])
            if not caller: break
            key=caller[1]
        line=int(re.search(r'line: (\d+)',loc[key])[1])
        print(f'{src}:{line}',name,src.read_text().splitlines()[line-1].strip(),flush=True)
