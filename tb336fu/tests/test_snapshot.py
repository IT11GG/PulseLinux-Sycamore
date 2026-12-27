import os,sys,tempfile,subprocess,unittest
from pathlib import Path

class Snapshot(unittest.TestCase):
    def test_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'kernel'
            p.mkdir()
            f=p/'Kbuild'
            f.write_text('baseline')
            def run(mode):
                return subprocess.run([sys.executable,'scripts/snapshot.py',mode],
                                      env=dict(os.environ,W=tmp,RADIO='0'),capture_output=True)
            self.assertEqual(run('record').returncode,0)
            self.assertEqual(run('check').returncode,0)
            extra=p/'ignored.o'
            extra.touch()
            self.assertIn(b'Changed workspace',run('check').stderr)
            extra.unlink()
            f.write_text('changed')
            self.assertIn(b'Changed workspace',run('check').stderr)
            f.unlink()
            f.symlink_to('other')
            self.assertIn(b'Changed workspace',run('check').stderr)
