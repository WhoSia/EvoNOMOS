import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from tools.audit_blind_frame import audit, canonical_sha256

SCRIPT = Path(__file__).resolve().parents[1] / 'tools/audit_blind_frame.py'


def make_frame():
    recs = [
        {'id': 10, 'full_name': 'py/a', 'language': 'Python', 'stars': 5000},
        {'id': 20, 'full_name': 'py/b', 'language': 'Python', 'stars': 4000},
        {'id': 30, 'full_name': 'rs/a', 'language': 'Rust', 'stars': 1500},
        {'id': 40, 'full_name': 'ts/a', 'language': 'TypeScript', 'stars': 3000},
    ]
    sha, nbytes = canonical_sha256(recs)
    return {'frame_id': 'toy', 'complete': False, 'eligible_records_list': recs,
            'eligible_records': 4, 'eligible_bytes': nbytes, 'eligible_canonical_sha256': sha,
            'exposed_masked': ['Py/Exposed'],
            'per_language': {'Python': {'items_retrieved': 2, 'total_count': 8},
                             'Rust': {'items_retrieved': 1, 'total_count': 2},
                             'TypeScript': {'items_retrieved': 1, 'total_count': 10}}}


def reseal(m):
    m['eligible_canonical_sha256'], m['eligible_bytes'] = canonical_sha256(m['eligible_records_list'])
    m['eligible_records'] = len(m['eligible_records_list'])
    return m


class AuditTests(unittest.TestCase):
    def test_clean_frame_passes(self):
        rep = audit(make_frame())
        self.assertTrue(rep['integrity']['ok'])
        self.assertEqual(rep['integrity']['records'], 4)
        self.assertFalse(rep['frame_complete'])

    def test_integrity_failures_flagged(self):
        m = make_frame()
        m['eligible_records_list'][0]['stars'] = 1
        rep = audit(m)
        self.assertFalse(rep['integrity']['sha256_match_claim'])
        self.assertFalse(rep['integrity']['ok'])
        m = make_frame()
        m['eligible_records_list'].reverse()
        rep = audit(m)
        self.assertFalse(rep['integrity']['id_sorted'])
        self.assertFalse(rep['integrity']['ok'])
        m = reseal(make_frame())
        m['eligible_records_list'].append(dict(m['eligible_records_list'][0]))
        rep = audit(reseal(m))
        self.assertEqual(rep['integrity']['unique_ids'], 4)
        self.assertFalse(rep['integrity']['ok'])
        m = make_frame()
        m['eligible_records_list'][0]['full_name'] = 'py/exposed'
        rep = audit(reseal(m))
        self.assertEqual(rep['integrity']['exposed_present'], ['py/exposed'])
        self.assertFalse(rep['integrity']['ok'])

    def test_bias_numbers(self):
        rep = audit(make_frame(), k=2)
        py = rep['languages']['Python']
        self.assertEqual(py['frame_records'], 2)
        self.assertEqual(py['coverage'], 0.25)
        self.assertEqual(py['population_share'], 0.4)
        self.assertEqual(py['frame_share'], 0.5)
        self.assertEqual(py['enrichment'], 1.25)
        self.assertEqual(py['star_floor'], 4000)
        self.assertEqual(py['expected_in_draw'], 1.0)
        self.assertEqual(rep['languages']['Rust']['coverage'], 0.5)
        self.assertEqual(rep['coverage_ratio_max_min'], 5.0)
        self.assertEqual(rep['unstratified_draw']['p_all_same_language'], round(1 / 6, 6))

    def test_cli_exit_codes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'm.json'
            path.write_text(json.dumps(make_frame()))
            run = subprocess.run([sys.executable, str(SCRIPT), str(path)], text=True, capture_output=True)
            self.assertEqual(run.returncode, 0)
            self.assertTrue(json.loads(run.stdout)['integrity']['ok'])
            tampered = make_frame()
            tampered['eligible_records_list'][0]['full_name'] = 'py/z'
            path.write_text(json.dumps(tampered))
            run = subprocess.run([sys.executable, str(SCRIPT), str(path)], text=True, capture_output=True)
            self.assertEqual(run.returncode, 1)


if __name__ == '__main__':
    unittest.main()
