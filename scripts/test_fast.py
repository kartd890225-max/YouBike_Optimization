import tempfile
import unittest
from pathlib import Path

import fast
from run import CAP, LOAD, INV, EPS, replay


class TestCompact(unittest.TestCase):
    def test_exp002_original_completion(self):
        # Reconstruct original R1-R8 including frozen self loops up to position 19.
        rows, report = fast.seed('S1')
        self.assertAlmostEqual(report[0],94.08)
        self.assertAlmostEqual(report[1],277.7936)
        padded = []
        for k in LOAD:
            visits = [r for r in rows if r[0]==k]
            padded.extend(visits)
            _,p,_,j,_,_,_,f,q,_ = visits[-1]
            padded.extend((k,t,j,j,0,0,f,f,q,0) for t in range(p+1,20))
        self.assertEqual(replay(fast.DIST,padded,19),report)
        # B1-B7, T4-T5. Extend empty slots with the last finish and stock.
        for i in fast.STATIONS:
            prev,stock = 0,INV[i]
            for l in range(2,56):
                an = [r for r in rows if r[3]==i and r[-1]==l]
                self.assertLessEqual(len(an),1)
                es,ef = an[0][6:8] if an else (prev,prev)
                self.assertGreaterEqual(es+EPS,prev)
                for r in padded:
                    evt = int(r in an)
                    ep,eu = r[4]*evt,r[5]*evt
                    self.assertLessEqual(ep+eu,LOAD[r[0]]*evt)
                    stock += eu-ep
                    self.assertLessEqual(max(abs(es-r[6]),abs(ef-r[7])),94.081*(1-evt)+EPS)
                self.assertTrue(0<=stock<=CAP[i])
                prev = ef
            self.assertEqual(stock,dict((r[0],r[2]) for r in report[4])[i])

    def test_all_columns_and_replay(self):
        for name,a,b in [('S1',1,0),('S2',0,1)]:
            initial = fast.seed(name)
            m,n,T,L = fast.build(a,b,initial)
            v = m.start()
            self.assertEqual(replay(fast.DIST,fast.decode(v,n)),initial[1])
            self.assertLess(T,161)
            self.assertLessEqual(L,28)
            for key in ['preV1_2','postV1_2','sV1_2','pickV1_2','qV1_2',
                        next(k for k,x in v.items() if k.startswith('arc') and x)]:
                with self.assertRaises(ValueError):
                    m.verify({**v,key:v[key]+1})
            with tempfile.TemporaryDirectory() as tmp:
                fast.emit(m,Path(tmp))
                text = (Path(tmp)/'scenario.inc').read_text()
                self.assertIn('Parameter warm(col)',text)
                self.assertIn('Set mapB(rr,col)',text)

    def test_reference_gate(self):
        self.assertTrue(fast.proven_optimum('1/1','solver',10,10,20,20))
        for status in ('3/14','3/8','timelimit','time limit reached'):
            self.assertFalse(fast.proven_optimum(status,'solver',10,10,20,20))
        for args in [('seed',10,10,20,20),('solver',10,10,0,0),
                     ('solver',10,11,20,20),('solver',10,10,20,19)]:
            self.assertFalse(fast.proven_optimum('optimal',*args))

    def test_exp003_normalization_and_decode(self):
        import csv
        from unittest.mock import patch
        initial,best,summary = fast.exp003()
        self.assertEqual(best,'S1')
        self.assertEqual([r[1] for r in summary],['3/8','3/8'])
        self.assertAlmostEqual(fast.score(initial[1]),1.0034643786939696)
        model,counts,T,slots = fast.build(fast.A,fast.B,initial)
        self.assertEqual((counts,slots),([17,17,17],20))
        self.assertGreater(T,94.08)
        with tempfile.TemporaryDirectory() as tmp:
            # Synthetic raw-format fixture from the verified warm start, no solver.
            raw = Path(tmp)/'raw.csv'
            with raw.open('w',newline='') as f:
                writer = csv.writer(f)
                writer.writerow([3,8,model.start()['z'],.8])
                writer.writerows(model.start().items())
            out = Path(tmp)/'decoded'
            with patch('sys.argv',['fast.py','--decode',str(raw)]), patch.object(
                    fast.tempfile,'mkdtemp',return_value=str(out)), patch.object(
                    fast.subprocess,'run',side_effect=AssertionError('must not solve')):
                fast.main()
            result = fast.read_csv(out/'comparison.csv')
            self.assertEqual(result[2]['source'],'EXP003 S1 seed')
            self.assertEqual(result[2]['gap10Met'],'False')
            self.assertEqual(len(fast.read_csv(out/'S3/routes.csv')),18)
            with raw.open('a') as f:
                f.write('z,0\n')
            with self.assertRaisesRegex(ValueError,'duplicate'):
                fast.read_raw(raw,model)

    def test_combined_equations_only(self):
        # Algebra check only. No reference values supplied to a solve.
        m,*_ = fast.build(1,1,fast.seed('S1'))
        self.assertAlmostEqual(m.start()['z'],94.08+277.7936)


if __name__=='__main__':
    unittest.main()
