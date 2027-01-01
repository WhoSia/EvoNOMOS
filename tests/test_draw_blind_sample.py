import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from tools.draw_blind_sample import draw, frame_sha256

SCRIPT = Path(__file__).resolve().parents[1] / 'tools/draw_blind_sample.py'


def make_manifest(names, complete=True, exposed=()):
    recs = sorted(({'id': 1000 + int(n.split('r')[-1]), 'full_name': n} for n in names),
                  key=lambda r: r['id'])
    return {'complete': complete, 'eligible_records_list': recs,
            'eligible_canonical_sha256': frame_sha256(recs),
            'exposed_masked': list(exposed)}


class DrawTests(unittest.TestCase):
    def setUp(self):
        self.names = [f'org/r{i}' for i in range(20)]

    def test_incomplete_refused_and_exploratory_labeled(self):
        m = make_manifest(self.names, complete=False)
        out, code = draw(m)
        self.assertEqual(code, 2)
        self.assertEqual(out['status'], 'HOLD')
        self.assertNotIn('drawn', out)
        out, code = draw(m, exploratory_incomplete=True)
        self.assertEqual(code, 0)
        self.assertEqual(out['certification'], 'EXPLORATORY_NON_CERTIFYING_INCOMPLETE_FRAME')

    def test_deterministic_and_order_independent(self):
        a = draw(make_manifest(self.names), seed=20270101)
        b = draw(make_manifest(list(reversed(self.names))), seed=20270101)
        self.assertEqual(a, b)
        self.assertEqual(a[0]['seed'], 20270101)
        self.assertEqual(len({r['id'] for r in a[0]['drawn']}), 3)

    def test_exposed_and_failed_are_recorded_and_refilled(self):
        m = make_manifest(self.names, exposed=['org/r0'])
        probe = draw(m, k=20, exploratory_incomplete=True)[0]
        dup = [r for r in probe['drawn'] if r['full_name'] == 'org/r0']
        self.assertEqual(dup, [])
        self.assertEqual(probe['exclusions'][0]['reason'], 'EXPOSED')
        target = probe['drawn'][0]['full_name']
        out, code = draw(m, failed={target: 'fewer than 500 first-parent commits'})
        self.assertEqual(code, 0)
        self.assertNotIn(target, [r['full_name'] for r in out['drawn']])
        self.assertEqual(out['exclusions'][0], {
            'id': probe['drawn'][0]['id'], 'full_name': target,
            'reason': 'fewer than 500 first-parent commits'})

    def test_missing_hash_is_not_certified(self):
        m = make_manifest(self.names)
        del m['eligible_canonical_sha256']
        out, code = draw(m)
        self.assertEqual(code, 3)
        self.assertEqual(out['status'], 'ERROR')
        self.assertNotIn('drawn', out)

    def test_non_positive_or_non_integer_k_rejected(self):
        m = make_manifest(self.names)
        for k in (0, -1, True, 1.5):
            out, code = draw(m, k=k)
            self.assertEqual(code, 6, k)
            self.assertEqual(out['status'], 'ERROR')

    def test_duplicate_identity_refused(self):
        m = make_manifest(self.names)
        m['eligible_records_list'].append({'id': 9999, 'full_name': 'ORG/R3'})  # distinct id, same name in another case
        m['eligible_canonical_sha256'] = frame_sha256(m['eligible_records_list'])
        self.assertEqual(draw(m)[1], 5)
        m = make_manifest(self.names)
        m['eligible_records_list'].append({'id': 1005, 'full_name': 'clone/r5'})
        m['eligible_canonical_sha256'] = frame_sha256(m['eligible_records_list'])
        out, code = draw(m, k=25)
        self.assertEqual(code, 5)
        self.assertEqual(out['reason'], 'duplicate repository identity in eligible list')

    def test_hash_mismatch_and_cli(self):
        m = make_manifest(self.names)
        m['eligible_records_list'][0]['full_name'] = 'tampered/repo'
        _, code = draw(m)
        self.assertEqual(code, 3)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'm.json'
            path.write_text(json.dumps(make_manifest(self.names, complete=False)))
            run = subprocess.run([sys.executable, str(SCRIPT), str(path)], text=True, capture_output=True)
            self.assertEqual(run.returncode, 2)
            self.assertEqual(json.loads(run.stdout)['status'], 'HOLD')


if __name__ == '__main__':
    unittest.main()
