"""Package checks operate on the exact set before extracting anything."""
import hashlib,subprocess,tempfile,unittest,shutil,re
from pathlib import Path

class Packages(unittest.TestCase):
    def test_graphics(self):
        with tempfile.TemporaryDirectory() as tmp:
            top=Path(tmp)
            (top/'archives').mkdir()
            for f in ['qemu.deb','archives/lib.deb']:
                (top/f).write_bytes(b'package')
            digest=hashlib.sha256(b'package').hexdigest()
            (top/'packages.sha256').write_text(f'{digest}  qemu.deb\n{digest}  archives/lib.deb\n')
            shutil.copy('graphics/check.sh',top)
            def check():
                return subprocess.run(['bash',top/'check.sh',top],capture_output=True).returncode
            self.assertEqual(check(),0)
            extra=top/'archives/other.deb'
            extra.touch()
            self.assertNotEqual(check(),0)
            extra.unlink()
            package=top/'archives/lib.deb'
            package.write_bytes(b'changed')
            self.assertNotEqual(check(),0)
            package.unlink()
            package.symlink_to(top/'qemu.deb')
            self.assertNotEqual(check(),0)
    def test_pins(self):
        for path in ['requirements.txt','requirements-build.txt']:
            rows=Path(path).read_text().splitlines()
            self.assertTrue(rows)
            for row in rows:
                self.assertRegex(row,r'^[\w.-]+==[\w.]+ --hash=sha256:[0-9a-f]{64}$')
