"""Unit tests for the runtime import-closure sign-flip harness."""
from __future__ import annotations

import importlib
import importlib.util
import pathlib
import sys
import tempfile
import unittest
from itertools import product

sys.dont_write_bytecode = True


def load_harness() -> object:
    """Load run.py from this folder without writing bytecode."""
    path = pathlib.Path(__file__).resolve().parent / 'run.py'
    spec = importlib.util.spec_from_file_location('runtime_import_closure_run', path)
    assert spec is not None and spec.loader is not None, 'cannot load %s' % path
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


RT = load_harness()
COMP = RT.COMP
PREV = RT.PREV


class RuntimeImportClosureTests(unittest.TestCase):
    def test_static_formulas_small_grid(self) -> None:
        for k, m, (s, formula) in product([1, 2, 6, 32], [1, 3, 5], list(RT.EDGE_FORMULAS.items())):
            files = COMP.gen_rooted(s, k, m)
            mods = RT.fixture_modules(files)
            edges = PREV.import_graph(files)[1]
            stats = RT.analyze_edges(s, mods, edges, k, m)
            el, eg = formula(k, m)
            self.assertAlmostEqual(stats['local'], el, places=9)
            self.assertEqual(stats['global_affected'], eg)

    def test_runtime_edges_and_closures(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            for k, m, s in product([2, 6], [2, 3], RT.ROOTED):
                files = COMP.gen_rooted(s, k, m)
                mods = RT.fixture_modules(files)
                static_edges = set(map(tuple, PREV.import_graph(files)[1]))
                d = COMP.write_fixture(tmp, s, k, m, '%s_%d_%d' % (s, k, m))
                traced = RT.trace_runtime_edges(s, k, m, d)
                self.assertTrue(traced['ok'])
                self.assertEqual(traced['calls'], m)
                runtime_edges = set(map(tuple, traced['edges']))
                if s == 'dip_registry_root':
                    expected = static_edges | {('app', 'p%d' % i) for i in range(m)}
                else:
                    expected = static_edges
                self.assertEqual(runtime_edges, expected)
                stats = RT.analyze_edges(s, mods, sorted(runtime_edges), k, m)
                el, eg = RT.RUNTIME_EDGE_FORMULAS[s](k, m)
                self.assertAlmostEqual(stats['local'], el, places=9)
                self.assertEqual(stats['global_affected'], eg)

    def test_runtime_threshold_and_tie(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            for k, m in product([1, 2, 6, 32], [1, 3, 5]):
                table = {}
                for s in ('concrete_root', 'dip_root', 'dip_registry_root'):
                    files = COMP.gen_rooted(s, k, m)
                    mods = RT.fixture_modules(files)
                    d = COMP.write_fixture(tmp, s, k, m, '%s_t_%d_%d' % (s, k, m))
                    traced = RT.trace_runtime_edges(s, k, m, d)
                    table[s] = RT.analyze_edges(s, mods, traced['edges'], k, m)
                fr = COMP.first_r_better(table['dip_registry_root'], table['concrete_root'])
                self.assertIsNotNone(fr)
                self.assertLessEqual(abs(fr - 1 / (k + 1)), RT.GRID_STEP)
                for r in RT.R_GRID:
                    a = COMP.expected_affected(table['dip_registry_root'], r)
                    b = COMP.expected_affected(table['dip_root'], r)
                    self.assertAlmostEqual(a, b, places=12)

    def test_reset_modules_purges_app_but_prev_purge_does_not(self) -> None:
        files = COMP.gen_rooted('concrete_root', 2, 2)
        mods = RT.fixture_modules(files)
        with tempfile.TemporaryDirectory() as tmp:
            d = COMP.write_fixture(tmp, 'concrete_root', 2, 2, 'purge_probe')
            RT.reset_modules(mods)
            sys.path.insert(0, d)
            try:
                importlib.import_module('app')
            finally:
                sys.path.remove(d)
            self.assertFalse(PREV.OURNAME('app'))
            self.assertIn('app', sys.modules)
            PREV.purge()
            self.assertIn('app', sys.modules)
            RT.reset_modules(mods)
            self.assertNotIn('app', sys.modules)

    def test_behavior_check_purged(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            for s in RT.ROOTED:
                d = COMP.write_fixture(tmp, s, 6, 3)
                ok, checks = RT.behavior_check_purged(s, 6, 3, d)
                self.assertTrue(ok, s)
                self.assertEqual(checks, 294)
                d1 = COMP.write_fixture(tmp, s, 1, 1, s + '_k1_m1')
                ok1, checks1 = RT.behavior_check_purged(s, 1, 1, d1)
                self.assertTrue(ok1, s)
                self.assertEqual(checks1, 28)


if __name__ == '__main__':
    unittest.main()
