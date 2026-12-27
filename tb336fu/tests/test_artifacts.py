import tempfile,unittest
from pathlib import Path
from artifacts import inventory,required

class Inventory(unittest.TestCase):
    def test_missing(self):
        for flag in '01':
            with tempfile.TemporaryDirectory() as tmp:
                w=Path(tmp)
                mods,tables,files=required(w,flag)
                for p in files+tables:
                    p.parent.mkdir(parents=True,exist_ok=True)
                    p.write_bytes(b'x')
                self.assertEqual(len(inventory(w,flag)[0]),2 if flag=='0' else 7)
                for p in set(files+tables):
                    p.unlink()
                    with self.subTest(flag=flag,path=p):
                        self.assertRaises(ValueError,inventory,w,flag)
                    p.write_bytes(b'x')
                mods[0].write_bytes(b'')
                self.assertRaises(ValueError,inventory,w,flag)
                self.assertRaises(ValueError,inventory,w,'false')
if __name__=='__main__': unittest.main()
