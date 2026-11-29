import os,subprocess,tempfile,unittest
from pathlib import Path
from history import baseline_paths,classify
P='docs/adr/0001-choice.md'
class History(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.repo=Path(self.tmp.name)
        self.git('init','-q','-b','main');self.git('config','user.name','Fixture');self.git('config','user.email','fixture@example.invalid')
        self.baseline=self.write('Status: Accepted','2024-01-01')
    def git(self,*args,day='2024-01-01'):
        return subprocess.check_output(['git','-C',str(self.repo),*args],env={**os.environ,'GIT_AUTHOR_DATE':day+'T00:00:00Z','GIT_COMMITTER_DATE':day+'T00:00:00Z'},stderr=subprocess.PIPE).decode().strip()
    def write(self,text,day):
        f=self.repo/P;f.parent.mkdir(parents=True,exist_ok=True)
        if text is None:f.unlink()
        else:f.write_text(text)
        self.git('add','-A');self.git('commit','-qm','fixture',day=day);return self.git('rev-parse','HEAD')
    def label(self,end):return classify(self.repo,self.baseline,end,P,365)
    def test_same_timestamp(self):
        end=self.write('Status: Superseded','2024-01-01');self.assertEqual(self.label(end)['label'],'positive')
    def test_merge_ignores_unintegrated_topic(self):
        self.git('checkout','-qb','topic');topic=self.write('Status: Superseded','2024-02-01');self.write('Status: Accepted','2024-03-01');self.git('checkout','-q','main');self.git('merge','--no-ff','-qm','merge','topic',day='2025-01-01');end=self.git('rev-parse','HEAD')
        self.assertEqual(self.label(end)['label'],'negative')
        with self.assertRaises(ValueError):classify(self.repo,topic,end,P)
    def test_deleted_and_readded(self):
        self.write(None,'2024-02-01');end=self.write('Status: Accepted','2025-01-01');self.assertEqual(self.label(end)['reason'],'path_missing_or_unreadable');self.assertEqual(baseline_paths(self.repo,self.baseline),[P])
    def test_after_horizon_delete(self):
        end=self.write(None,'2025-01-01');r=self.label(end);self.assertEqual(r['label'],'negative');self.assertEqual(r['blobs_read'],1)
    def test_rollback_and_incomplete(self):
        end=self.write('Status: Accepted\nnote','2024-03-01');self.assertEqual(self.label(end)['reason'],'insufficient_history');end=self.write('Status: Superseded','2024-02-01');self.assertEqual(self.label(end)['reason'],'clock_rollback')
    def test_equal_horizon_timestamp(self):
        self.write('Status: Accepted\nnote','2024-12-31');end=self.write('Status: Superseded','2024-12-31');self.assertEqual(self.label(end)['label'],'positive')
    def test_symlink_and_sha(self):
        target=self.repo/'docs/adr/0002-link.md';target.symlink_to('0001-choice.md');self.git('add','-A');self.git('commit','-qm','link');end=self.git('rev-parse','HEAD');self.assertEqual(baseline_paths(self.repo,end),[P]);self.assertRaises(ValueError,baseline_paths,self.repo,'HEAD')
if __name__=='__main__':unittest.main(verbosity=2)
