"""Only mutate a disposable DTB. No board or source tree access."""
import os,sys,tempfile,shutil,subprocess
from pathlib import Path
from artifacts import tree
src=Path(os.environ['W'])/tree
with tempfile.TemporaryDirectory() as tmp:
    f=Path(tmp)/'bad.dtb'
    ph=subprocess.check_output(['fdtget','-t','x',src,'/soc/syscon@14000000','phandle'],text=True).strip()
    for args,expected in [
        (['-t','s',f,'/soc/ovl@14002000','status','okay'],'not disabled'),
        (['-t','s',f,'/soc/watchdog@1c007000','status','disabled'],'availability differs'),
        (['-t','x',f,'/soc/watchdog@1c007000','clocks',ph,'0'],'syscon@14000000')]:
        shutil.copyfile(src,f)
        subprocess.run(['fdtput',*args],check=True)
        result=subprocess.run([sys.executable,'tests/dt_inventory.py',f,tmp],capture_output=True,text=True)
        if not result.returncode or expected not in result.stderr: raise ValueError(result)
        print('PASS rejected',args[3:])
