import unittest
from copy import deepcopy
from relations import build,validate,common_edges
from arms import ledger
class Relations(unittest.TestCase):
    def fixture(self):
        s='A depends on B.'
        f=[{'id':'a','start':0,'end':1,'type':'decision','text':'A'},{'id':'b','start':13,'end':14,'type':'dependencies','text':'B'}]
        e=[{'id':'e','from':'a','to':'b','relation':'depends_on','start':0,'end':15,'evidence':s}]
        return s,f,e
    def test_equal(self):
        s,f,e=self.fixture();p=build(s,f,e,2000);expected=([(x['id'],x['text']) for x in f],common_edges(s,ledger(s,f),e));self.assertNotEqual(p['arms']['A1'],p['arms']['A2'])
        for a,v in p['arms'].items():self.assertTrue(validate(v,a,expected))
    def test_bad_edge(self):
        s,f,e=self.fixture();bad=deepcopy(e);bad[0]['to']='future'
        with self.assertRaises(ValueError):build(s,f,bad,2000)
        bad=deepcopy(e);bad[0]['evidence']='invented'
        with self.assertRaises(ValueError):build(s,f,bad,2000)
    def test_mutation(self):
        s,f,e=self.fixture();p=build(s,f,e,2000);expected=([(x['id'],x['text']) for x in f],common_edges(s,ledger(s,f),e));a=p['arms']['A1'];a['relationship_register'][0]['relation']='supersedes'
        with self.assertRaises(ValueError):validate(a,'A1',expected)
        with self.assertRaises(ValueError):build(s,f,e,1)
if __name__=='__main__':unittest.main(verbosity=2)
