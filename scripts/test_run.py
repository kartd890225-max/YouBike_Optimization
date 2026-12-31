import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch
import run
from fractions import Fraction as F
from run import CAP, INV, MIN, W, bounds, conserve, construct, replay, include

# Synthetic distances only. Never passed to a production solve.
D = {(i,j):F(0) for i in CAP for j in CAP}


class Replay(unittest.TestCase):
    def setUp(self):
        self.rows = construct(D)[0]

    def reject(self, reason, *rows):
        with self.assertRaisesRegex(ValueError,reason):
            replay(D,rows)

    def test_empty_unload(self):
        self.reject('load',('V1',2,'O','B',0,1,0,5,0,1))

    def test_overload(self):
        self.reject('load',('V1',2,'O','C',9,0,0,21,9,1))

    def test_mixed(self):
        self.reject('mixed',('V1',2,'O','C',1,1,0,7,0,1))

    def test_zero(self):
        self.reject('empty visit',('V1',2,'O','C',0,0,0,0,0,1))

    def test_restart(self):
        self.reject('restart',('V1',2,'O','O',0,0,0,0,0,0),('V1',3,'O','C',1,0,0,5,1,2))

    def test_overlap(self):
        self.reject('overlap',*self.rows,('V2',2,'O','C',1,0,0,5,1,None),
                    ('V2',3,'C','B',0,1,6,11,0,None))

    def test_negative_then_legal(self):
        self.reject('inventory',*self.rows,('V2',2,'O','B',1,0,0,5,1,None),
                    ('V2',3,'B','B1',0,1,5,10,0,None))

    def test_over_capacity_then_legal(self):
        # E: 13 -> 18 -> 13 -> 12. All other final stocks unchanged.
        self.reject('inventory',*self.rows,('V2',2,'O','B1',5,0,0,13,5,None),
                    ('V2',3,'B1','E',0,5,13,26,0,None),('V2',4,'E','B1',5,0,26,39,5,None),
                    ('V2',5,'B1','C',0,5,57,70,0,None),('V2',6,'C','E',5,0,70,83,5,None),
                    ('V2',7,'E','B1',0,5,83,96,0,None))

    def test_order(self):
        rows = self.rows+[('V2',2,'O','C',1,0,201,206,1,8),('V2',3,'C','B',0,1,206,211,0,6)]
        events = replay(D,rows)[3]
        self.assertEqual([e[3] for e in events if e[0]=='C'],[2,4,6,8,10,12,2])

    def test_idle(self):
        t,c,_,_,_,crews = replay(D,self.rows)
        self.assertEqual((t,c),(200,348))
        self.assertEqual([v[-1] for v in crews],[240,60,48])

    def test_e(self):
        self.assertEqual((MIN['E'],CAP['E']-MIN['E']),(5,12))
        self.assertEqual(replay(D,self.rows)[4][4][2],12)

    def test_terminal(self):
        self.reject('terminal load',*self.rows[:-1])

    def test_conservation(self):
        conserve(INV,{})
        with self.assertRaisesRegex(ValueError,'conservation'):
            conserve(INV,{'V1':1})

    def test_bounds(self):
        for distance in [0,F(1,3),F(5,12)]:
            dist = {ij:distance if ij[0]!=ij[1] else F(0) for ij in D}
            for scenario in ('S1','S2','S3'):
                info = bounds(dist,scenario,[F(100),F(300)])
                t,c,delta,r,e,bound,a,b = info
                self.assertTrue((r-1)*delta<=bound<r*delta)
                self.assertEqual(e,1+3*(r-1))
                self.assertEqual(bound*(a+b*W),a*t+b*c)
                self.assertIn(f'R /1*{r}/',include(dist,info))

    def test_prepare(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/'output').mkdir()
            path = root/'test.csv'
            run.write(path,'km '+' '.join(CAP),[[i,*[int(j!=i) for j in CAP]] for i in CAP])
            with patch.object(run,'ROOT',root), patch('sys.argv',['run.py',str(path),'--prepare','--source','synthetic']):
                run.main()
            folder, = (root/'output').iterdir()
            for scenario in ('S1','S2'):
                self.assertTrue((folder/scenario/'data.inc').exists())
            self.assertFalse((folder/'S3').exists())
            self.assertEqual(len((folder/'construction/routes.csv').read_text().splitlines()),17)
            path.write_text('km,A\nA,0\n')
            with self.assertRaisesRegex(ValueError,'7x7'):
                run.matrix(path)

    def test_official_matrix(self):
        path = run.ROOT/'input/distance_matrix.csv'
        dist = run.matrix(path)
        self.assertEqual(path.read_text().splitlines()[0], 'I,A,B,C,D,E,B1,O')
        self.assertEqual(len(dist),49)
        self.assertTrue(all(dist[j,i]==v and (i==j)==(v==0) for (i,j),v in dist.items()))
        self.assertEqual(dist['O','C']/F(25,60),F('6.024'))
        self.assertEqual(dist['B1','B'],F('0.67'))
        self.assertEqual(bounds(dist,'S1')[:6], (F('265.28'),F('461.5872'),F('5.216'),51,151,F('265.28')))
        self.assertEqual(bounds(dist,'S2')[3:6],(99,295,F('461.5872')/W))
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp)/'bad.csv'
            bad.write_text(path.read_text().replace('1.89','1.88',1))
            with self.assertRaisesRegex(ValueError,'asymmetric'):
                run.matrix(bad)

    def test_s3_guard(self):
        with self.assertRaisesRegex(ValueError,'references'):
            bounds(D,'S3')


if __name__=='__main__':
    unittest.main()
