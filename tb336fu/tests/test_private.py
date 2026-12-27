import subprocess,tempfile,unittest
from pathlib import Path

class Workspace(unittest.TestCase):
    def test_mode_and_links(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'w'
            p.mkdir(mode=0o700)
            def verify(name):
                return subprocess.run(['bash','-c','source scripts/workspace.sh; private "$1"',
                                       'check',name],capture_output=True).returncode
            self.assertEqual(verify(p),0)
            alias=Path(tmp)/'alias'
            alias.symlink_to(p)
            self.assertNotEqual(verify(alias),0)
            self.assertNotEqual(verify('scripts'),0)
            p.chmod(0o755)
            self.assertNotEqual(verify(p),0)
