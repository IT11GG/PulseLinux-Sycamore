"""Compare build inputs, ignored files, symbolic links and generated objects."""
import hashlib,os,sys,stat,json
from pathlib import Path
w=Path(os.environ['W'])
roots=['kernel','phase2b','phase2c','tb336fu_minimal','tb336fu_development',
       'virt','schema','ext','bb','env','ram']
top=Path(__file__).resolve().parents[1]
def inventory():
    yield ['RADIO',os.environ['RADIO']]
    for folder in ['scripts','tests','config','hardware','dt','src','initramfs']:
        for path in sorted((top/folder).rglob('*')):
            if path.is_file() and '__pycache__' not in path.parts:
                yield [str(path.relative_to(top)),hashlib.sha256(path.read_bytes()).hexdigest()]
    yield ['requirements.txt',hashlib.sha256((top/'requirements.txt').read_bytes()).hexdigest()]
    yield ['requirements-build.txt',hashlib.sha256((top/'requirements-build.txt').read_bytes()).hexdigest()]
    for key,root in [(r,w/r) for r in roots]+[('venv',(w/'env').resolve())]:
        if root.is_symlink():
            yield [key,'link',os.readlink(root)]
            continue
        for base,dirs,files in os.walk(root):
            dirs.sort()
            for name in sorted(dirs+files):
                p=Path(base,name)
                if '.git'==name and p.is_dir() and not p.is_symlink():
                    dirs.remove(name)
                    continue
                path=key+'/'+str(p.relative_to(root))
                mode=p.lstat().st_mode
                if stat.S_ISLNK(mode):
                    yield [path,'link',os.readlink(p)]
                elif stat.S_ISREG(mode):
                    with p.open('rb') as f:
                        yield [path,mode,hashlib.file_digest(f,'sha256').hexdigest()]
                elif stat.S_ISDIR(mode):
                    yield [path,mode]
                else: raise ValueError(path)
def main():
    expected=w/'snapshot.jsonl'
    dst=w/'snapshot.new'
    with dst.open('w') as f:
        for row in inventory():
            print(json.dumps(row),file=f)
    if sys.argv[1]=='check':
        import itertools
        with expected.open() as a,dst.open() as b:
            for x,y in itertools.zip_longest(a,b):
                if x!=y: raise SystemExit(f'Changed workspace: {x!r} vs {y!r}')
    elif sys.argv[1]=='record': dst.replace(expected)
    else: raise ValueError('mode')
if __name__=='__main__': main()
