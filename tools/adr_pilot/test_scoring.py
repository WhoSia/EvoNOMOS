import unittest
from copy import deepcopy
from scoring import score
M=['m1','m2']
class Scoring(unittest.TestCase):
    def fixture(self):
        frame=[{'id':i,'cluster':c} for i,c in [('a','x'),('b','x'),('c','y')]]
        labels=[{'id':i,'label':y} for i,y in [('a','positive'),('b','unknown'),('c','negative')]]
        pred=[{'id':i,'model':m,'arm':a,'p':p} for i,ps in [('a',(.2,.8)),('b',(.2,.8)),('c',(.1,.3))] for m in M for a,p in zip(('A1','A2'),ps)]
        return frame,labels,pred
    def test_cluster_and_bounds(self):
        f,l,p=self.fixture();r=score(f,l,p,M);self.assertAlmostEqual(r['combined']['complete_case_delta'],-.26)
        lo,hi=r['combined']['full_frame_delta_bounds'];self.assertAlmostEqual(lo,-.26);self.assertAlmostEqual(hi,.04);self.assertEqual(r['labels'],{'positive':1,'negative':1,'unknown':1})
        self.assertEqual(r['per_model']['m1']['auc_pooled'],{'A1':1,'A2':1})
    def test_missing_and_invalid(self):
        f,l,p=self.fixture()
        for bad in [p[:-1],p+[p[0]],p+[{**p[0],'id':'extra'}]]:
            with self.assertRaises(ValueError):score(f,l,bad,M)
        for value in [True,float('nan'),-1,1.01]:
            bad=deepcopy(p);bad[0]['p']=value
            with self.assertRaises(ValueError):score(f,l,bad,M)
        with self.assertRaises(ValueError):score(f,l[:-1],p,M)
    def test_one_class_and_all_unknown(self):
        f,l,p=self.fixture();l[-1]['label']='unknown';self.assertIsNone(score(f,l,p,M)['per_model']['m1']['auc_pooled']['A1'])
        for x in l:x['label']='unknown'
        r=score(f,l,p,M);self.assertIsNone(r['combined']['complete_case_delta']);self.assertEqual(r['combined']['clusters_with_known'],0)
    def test_common_unknown_label(self):
        f=[{'id':'a','cluster':'x'}];l=[{'id':'a','label':'unknown'}];p=[{'id':'a','model':m,'arm':a,'p':v} for m,ps in [('m1',(.2,.8)),('m2',(.8,.2))] for a,v in zip(('A1','A2'),ps)]
        self.assertEqual(score(f,l,p,M)['combined']['full_frame_delta_bounds'],[0,0])
if __name__=='__main__':unittest.main(verbosity=2)
