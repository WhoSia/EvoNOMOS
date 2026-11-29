import unittest
from copy import deepcopy
from frame import candidate,frame,digest,split
from arms import ledger,pair,validate

class Pilot(unittest.TestCase):
    def records(self):
        return [{'repo':r,'cluster':c,'snapshot':'a'*40,'tree_complete':True,'paths':['docs/adr/0001-choice.md','docs/adr/0002-other.markdown','docs/adr/0003-template.md','docs/adr/README.md','docs/foo/0004-else.md']} for r,c in [('x/a','x'),('x/b','x'),('y/c','y'),('z/d','z')]]
    def test_paths(self):
        self.assertTrue(candidate('docs/ADR/0001-choice.md'));self.assertTrue(candidate('decisions/ADR-002.md'))
        for p in ['docs/adr/0003-template.md','docs/adr/examples/0001-x.md','docs/adr/README.md','docs/foo/0001.md','docs/adr/../0001.md']:self.assertFalse(candidate(p),p)
    def test_cluster_split(self):
        r=frame(self.records());self.assertEqual(len(r),8)
        a=split(r,digest(r),'1'*64,1,cap=1);self.assertEqual(len(a['selected']),4)
        self.assertEqual(a,split(r,digest(r),'1'*64,1,cap=1));self.assertEqual(r,frame(list(reversed(self.records()))))
        c={x['cluster'] for x in a['selected'] if x['split']=='calibration'};e={x['cluster'] for x in a['selected'] if x['split']=='evaluation'};self.assertFalse(c&e)
    def test_frame_rejection(self):
        r=self.records();r[0]['tree_complete']=False
        with self.assertRaises(ValueError):frame(r)
        r=frame(self.records())
        for h,p,k in [('0'*64,'1'*64,1),(digest(r),'xyz',1),(digest(r),'1'*64,3)]:
            with self.assertRaises(ValueError):split(r,h,p,k)
    def facts(self):return 'Use SQLite. Review if load changes.',[{'id':'a','start':0,'end':11,'type':'decision','text':'Use SQLite.'},{'id':'b','start':12,'end':35,'type':'review_triggers','text':'Review if load changes.'}]
    def test_pair(self):
        source,facts=self.facts();r=pair(source,facts,2000);self.assertEqual(r['characters']['A1'],r['characters']['A2']);self.assertNotEqual(r['arms']['A1'],r['arms']['A2'])
        self.assertEqual(r['uncovered_source_characters'],1)
        f=ledger(source,facts)
        for a in ('A1','A2'):self.assertTrue(validate(f,r['arms'][a],a))
    def test_payload_rejection(self):
        source,facts=self.facts();f=ledger(source,facts);r=pair(source,facts,2000)['arms']['A1'];r[0]['facts'].append({'id':'z','text':'future outcome'})
        with self.assertRaises(ValueError):validate(f,r,'A1')
        with self.assertRaises(ValueError):pair(source,facts,1)
        bad=deepcopy(facts);bad[0]['text']='Made up text'
        with self.assertRaises(ValueError):ledger(source,bad)
        bad=deepcopy(facts);bad[1]['id']='a'
        with self.assertRaises(ValueError):ledger(source,bad)
if __name__=='__main__':unittest.main(verbosity=2)
