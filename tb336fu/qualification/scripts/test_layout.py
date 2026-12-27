import unittest
from layout import check, physical, M, LIMIT, unique


class Layout(unittest.TestCase):
    def setUp(self):
        self.p = dict(kernel=[2*M,M], dtb=[3*M,M], initramfs=[4*M,M], loader=[5*M,M])
        self.args = [[(0,7*M)], [(M,6*M)], [(0,M)], dict.fromkeys(self.p,M), 0]

    def test_synthetic_adjacent(self):
        check(self.p,*self.args)

    def test_untrusted(self):
        for p in (self.p,dict(self.p, verified=True),{}):
            with self.assertRaises(ValueError):
                physical(p)
        with self.assertRaises(ValueError):
            unique([('loader',1),('loader',2)])

    def test_invalid(self):
        for key,value in [('loader',[6*M,M]),('kernel',[2*M+8,M]),('dtb',[3*M,3*M]),
                          ('loader',[4*M,M]),('loader',[5*M,0]),('loader',[-1,M]),
                          ('loader',[True,M]),('loader',[5*M,M-1]),('loader',[LIMIT-8,9]),
                          ('loader',[5*M,1.5]),('loader',[5*M,M+1]),('dtb',[3*M+1,M])]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                check(dict(self.p,**{key:value}),*self.args)
        for i,v in enumerate([[],[(M,3*M),(4*M,6*M)],[(5*M,6*M)],{},1]):
            args = self.args.copy()
            args[i] = v
            with self.subTest(index=i), self.assertRaises(ValueError):
                check(self.p,*args)
        self.args[0] = self.args[1] = [(0,LIMIT)]
        self.p['initramfs'] = [33*1024*M,M]
        with self.assertRaisesRegex(ValueError,'window'):
            check(self.p,*self.args)


if __name__ == '__main__':
    unittest.main()
