import unittest
from copy import deepcopy
from itertools import product
from statistics import mean
from factorial import CELLS,WEIGHTS,build_cells,bounds
from relations import build
class Factorial(unittest.TestCase):
    def fixture(self):
        s='A depends on B.'
        f=[{'id':'a','start':0,'end':1,'type':'decision','text':'A'},{'id':'b','start':13,'end':14,'type':'dependencies','text':'B'}]
        e=[{'id':'e','from':'a','to':'b','relation':'depends_on','start':0,'end':15,'evidence':s}]
        return s,f,e
    def test_cells(self):
        s,f,e=self.fixture();c,length=build_cells(s,f,e,2000);original=build(s,f,e,2000)['arms']
        self.assertEqual(c['A1'],original['A1']);self.assertEqual(c['A2'],original['A2'])
        self.assertEqual([x['section'] for x in c['A1']['sections']],[x['section'] for x in c['X01']['sections']])
        self.assertEqual([x['section'] for x in c['A2']['sections']],[x['section'] for x in c['X10']['sections']])
        self.assertEqual(c['A1']['relationship_register'],c['X10']['relationship_register'])
        before=deepcopy(c['X10']);c['A1']['relationship_register'][0]['relation']='invalidates';self.assertEqual(c['X10'],before)
        with self.assertRaises(ValueError):build_cells(s,f,e,1)
    def rows(self):
        p=dict(zip(CELLS,(.1,.4,.2,.8)));q=dict(zip(CELLS,(.7,.3,.5,.1)))
        return [{'id':'a','cluster':'x','label':'unknown','p':{'m1':p,'m2':q}},{'id':'b','cluster':'x','label':'positive','p':{'m1':q,'m2':p}},{'id':'c','cluster':'y','label':'unknown','p':{'m1':q,'m2':q}}]
    def test_bounds_against_enumeration(self):
        rows=self.rows();m=['m1','m2'];got=bounds(rows,m)
        for k,w in WEIGHTS.items():
            values=[]
            for a,c in product((0,1),repeat=2):
                d=[mean(sum(z*(r['p'][model][cell]-y)**2 for z,cell in zip(w,CELLS)) for model in m) for r,y in zip(rows,(a,1,c))]
                values.append(((d[0]+d[1])/2+d[2])/2)
            self.assertAlmostEqual(got[k]['bounds'][0],min(values));self.assertAlmostEqual(got[k]['bounds'][1],max(values))
        self.assertAlmostEqual(got['diagonal']['complete_case'],got['order']['complete_case']+got['placement']['complete_case'])
    def test_reject_incomplete(self):
        r=self.rows();del r[0]['p']['m1']['X01']
        with self.assertRaises(ValueError):bounds(r,['m1','m2'])
    def test_counterexample(self):
        r=[{'id':'a','cluster':'x','label':'negative','p':{m:dict(zip(CELLS,(.5,.7,.1,.5))) for m in ('m1','m2')}}]
        b=bounds(r,['m1','m2']);self.assertAlmostEqual(b['diagonal']['complete_case'],0);self.assertLess(b['order']['complete_case'],0);self.assertGreater(b['placement']['complete_case'],0)
if __name__=='__main__':unittest.main(verbosity=2)
