import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / 'tools/delta_n_estimator.py'


class GitPathTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo = Path(self.tmp.name)
        self.git('init', '-q')
        self.git('config', 'user.name', 'Test')
        self.git('config', 'user.email', 'test@example.invalid')
        (self.repo / 'a.txt').write_text('one\ntwo\n')
        self.git('add', '.')
        self.git('commit', '-qm', 'base')
        self.base = self.git('rev-parse', 'HEAD').strip()
        self.data = self.repo / 'input.json'
        rows = [dict(cluster=i, kind=k, concrete=c, interface=t)
                for i in range(4) for k,c,t in [('S',5,1),('K',1,2)]]
        self.data.write_text(json.dumps(dict(h=3, events=rows)))

    def git(self, *args):
        return subprocess.check_output(['git', '-C', str(self.repo), *args], text=True)

    def run_cli(self, target):
        return subprocess.run([sys.executable, str(SCRIPT), str(self.data), '--bootstrap',
            '100', '--diff', str(self.repo), self.base, target], text=True, capture_output=True)

    def test_text_diff_and_empty_diff(self):
        (self.repo / 'a.txt').write_text('one\nthree\n')
        (self.repo / 'b.txt').write_text('new\n')
        self.git('add', 'a.txt', 'b.txt')
        self.git('commit', '-qm', 'change')
        run = self.run_cli('HEAD')
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(json.loads(run.stdout)['git_diff'], {'files':2, 'lines':3})
        run = self.run_cli(self.base)
        self.assertEqual(json.loads(run.stdout)['git_diff'], {'files':0, 'lines':0})

    def test_binary_and_bad_revision_fail(self):
        (self.repo / 'data.bin').write_bytes(b'\x00\x01')
        self.git('add', 'data.bin')
        self.git('commit', '-qm', 'binary')
        run = self.run_cli('HEAD')
        self.assertNotEqual(run.returncode, 0)
        self.assertIn('binary or renamed', run.stderr)
        self.assertNotEqual(self.run_cli('not-a-revision').returncode, 0)

    def test_rename_fails_closed(self):
        self.git('mv', 'a.txt', 'renamed.txt')
        self.git('commit', '-qm', 'rename')
        run = self.run_cli('HEAD')
        self.assertNotEqual(run.returncode, 0)
        self.assertIn('binary or renamed', run.stderr)


if __name__ == '__main__':
    unittest.main()
