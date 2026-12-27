from pathlib import Path
import hashlib,os,sys,json,subprocess
sys.path.insert(0,'tests')
from artifacts import required
w=Path(os.environ['W'])
log=Path(os.environ['LOG'])
mods,tables,files=required(w,os.environ['RADIO'])
def digest(p):
    with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def run(*args):
    return subprocess.check_output(args,text=True).strip()
paths=sorted(set(files+tables+list((w/'tb336fu_development').rglob('*.ko'))))
with (log/'artifacts.sha256').open('w') as f:
    for p in paths: print(digest(p),p.relative_to(w),sep='  ',file=f)
sources={}
for name in ['kernel','phase2b/sparse-src','phase2c/clean']:
    if (w/name).exists():
        sources[name]=run('git','-C',w/name,'rev-parse','HEAD','HEAD^{tree}').splitlines()
versions={tool:run(tool,'--version').splitlines()[0] for tool in
          'git python3 make clang ld.lld gcc aarch64-linux-gnu-gcc dtc qemu-system-aarch64'.split()}
manifest=dict(sources=sources,versions=versions,radio=os.environ['RADIO'],
              python=run(w/'env/bin/pip','freeze').splitlines(),
              tool_packages=run('dpkg-query','-W','-f=${binary:Package}=${Version}\\n',
                                'clang','llvm','lld','gcc','qemu-system-arm','device-tree-compiler',
                                'gcc-aarch64-linux-gnu','libssl-dev','libelf-dev','python3').splitlines(),
              inputs={str(p):digest(p) for name in ['config','dt','hardware','src','tests','scripts','initramfs','requirements.txt','requirements-build.txt']
                      for p in ([Path(name)] if Path(name).is_file() else Path(name).rglob('*'))
                      if p.is_file() and '__pycache__' not in p.parts},
              artifacts={str(p.relative_to(w)):p.stat().st_size for p in paths},
              warnings={p.name:p.read_bytes().count(b'warning:') for p in log.glob('*.log')})
(log/'build-manifest.json').write_text(json.dumps(manifest,indent=2,sort_keys=True)+'\n')
