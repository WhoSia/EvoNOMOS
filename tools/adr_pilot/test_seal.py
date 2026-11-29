import unittest
from copy import deepcopy
from seal import freeze,evaluate
import test_scoring
M=test_scoring.M
class Seal(unittest.TestCase):
    def test_join(self):
        f,l,p=test_scoring.Scoring().fixture();s=freeze(f,p,M);r=evaluate(s,f,p,M,l);self.assertEqual(r['decisions'],3);self.assertEqual(s['prediction_count'],12)
    def test_changed_after_seal(self):
        f,l,p=test_scoring.Scoring().fixture();s=freeze(f,p,M)
        p2=deepcopy(p);p2[0]['p']=.7
        with self.assertRaises(ValueError):evaluate(s,f,p2,M,l)
        f2=deepcopy(f);f2[0]['cluster']='altered'
        with self.assertRaises(ValueError):evaluate(s,f2,p,M,l)
        with self.assertRaises(ValueError):evaluate(s,f,p,list(reversed(M)),l)
        with self.assertRaises(ValueError):freeze(f,p[:-1],M)
if __name__=='__main__':unittest.main(verbosity=2)
