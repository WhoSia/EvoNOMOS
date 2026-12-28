"""Runtime import-closure boundary of the composition-root sign flip.

Run from this folder: python3 run.py > result.json
Standard library only. The rooted fixtures and the static AST graph come from the
sealed composition_root_signflip / interface_coupling_signflip harnesses (imported,
not copied). Protocol: protocol.txt (sealed before this harness existed).
"""
from __future__ import annotations

import builtins
import importlib
import importlib.util
import json
import pathlib
import sys
import tempfile
from itertools import product
from typing import Any, Dict, List, Optional, Set, Tuple

K_GRID = list(range(1, 33))
M_GRID = [1, 2, 3, 5]
R_GRID = [i / 100 for i in range(101)]
PRIMARY_K, PRIMARY_M = 6, 3
GRID_STEP = 0.0101
ROOTED = ('concrete_root', 'relay_root', 'dip_root', 'dip_registry_root', 'over_root')
STATIC_IMPORT_STRUCTURES = ('concrete_root', 'relay_root', 'dip_root', 'over_root')
EDGE_FORMULAS = {
    'concrete_root': lambda k, m: (k + 2, k + m + 1),
    'relay_root': lambda k, m: (k + 3, k + m + 2),
    'dip_root': lambda k, m: (2, k + m + 2),
    'dip_registry_root': lambda k, m: (1, k + m + 2),
    'over_root': lambda k, m: (2, 2 * k + m + 2),
}
RUNTIME_EDGE_FORMULAS = dict(EDGE_FORMULAS)
RUNTIME_EDGE_FORMULAS['dip_registry_root'] = lambda k, m: (2, k + m + 2)


def load_sibling(folder: str, filename: str) -> Any:
    """Load a sealed sibling harness module without writing bytecode into its folder."""
    path = pathlib.Path(__file__).resolve().parent.parent / folder / filename
    assert path.is_file(), 'missing sibling harness: %s' % path
    spec = importlib.util.spec_from_file_location('sibling_' + folder + '_' + path.stem, path)
    assert spec is not None and spec.loader is not None, 'cannot load %s' % path
    mod = importlib.util.module_from_spec(spec)
    previous = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(mod)
    finally:
        sys.dont_write_bytecode = previous
    return mod


COMP = load_sibling('composition_root_signflip', 'run.py')
PREV = COMP.PREV


def fixture_modules(files: Dict[str, str]) -> List[str]:
    """Sorted local module names of one generated fixture."""
    return sorted(f[:-3] for f in files)


def reset_modules(mods: List[str]) -> None:
    """Purge every fixture module, including 'app' (PREV.purge omits app)."""
    modset = set(mods)
    for name in list(sys.modules):
        if name in modset or name == 'app' or PREV.OURNAME(name):
            del sys.modules[name]
    importlib.invalidate_caches()


def trace_runtime_edges(structure: str, k: int, m: int, dirpath: str) -> Dict[str, Any]:
    """Load and exercise one fixture, recording local-module runtime import edges."""
    assert structure in ROOTED and k >= 1 and m >= 1, 'bad structure or grid'
    files = COMP.gen_rooted(structure, k, m)
    mods = fixture_modules(files)
    modset = set(mods)
    reset_modules(mods)
    edges: Set[Tuple[str, str]] = set()
    orig_import = builtins.__import__
    orig_import_module = importlib.import_module

    def traced_import(name: str, globals: Any = None, locals: Any = None,
                      fromlist: Any = (), level: int = 0) -> Any:
        src = (globals or {}).get('__name__')
        root = name.split('.')[0]
        if src in modset and root in modset:
            edges.add((src, root))
        return orig_import(name, globals, locals, fromlist, level)

    def traced_import_module(name: str, package: Optional[str] = None) -> Any:
        src = sys._getframe(1).f_globals.get('__name__')
        root = name.split('.')[0]
        if src in modset and root in modset:
            edges.add((src, root))
        return orig_import_module(name, package)

    previous_bytecode = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    sys.path.insert(0, dirpath)
    builtins.__import__ = traced_import
    importlib.import_module = traced_import_module
    try:
        app = orig_import_module('app')
        ok = True
        calls = 0
        for i in range(m):
            calls += 1
            ok = ok and app.compute(i, 7) == (7 * (i + 1)) % 97
        return dict(edges=sorted(edges), ok=ok, calls=calls)
    finally:
        builtins.__import__ = orig_import
        importlib.import_module = orig_import_module
        sys.path.remove(dirpath)
        sys.dont_write_bytecode = previous_bytecode
        reset_modules(mods)


def analyze_edges(structure: str, mods: List[str], edges: List[Tuple[str, str]],
                  k: int, m: int) -> Dict[str, Any]:
    """Closures and expected-cost inputs on one edge set (same estimator as df351fdf)."""
    providers = ['p%d' % i for i in range(m)]
    local_closures = [len(PREV.closure(mods, edges, {p})) for p in providers]
    global_seeds = set(providers) | ({'interface'} if 'interface' in mods else set())
    global_affected = len(PREV.closure(mods, edges, global_seeds))
    return dict(structure=structure, k=k, m=m, modules=len(mods), edges=len(edges),
                local=sum(local_closures) / m, global_affected=global_affected,
                provider_closures=local_closures)


def measure_grid() -> Tuple[Dict[Tuple[str, int, int], Dict[str, Any]],
                            Dict[Tuple[str, int, int], Dict[str, Any]],
                            Dict[Tuple[str, int, int], Dict[str, Any]]]:
    """Trace every rooted structure on the whole (k, m) grid.

    Returns (records, static_table, runtime_table) keyed by (structure, k, m).
    """
    records, static_table, runtime_table = {}, {}, {}
    with tempfile.TemporaryDirectory() as tmp:
        for k in K_GRID:
            for m in M_GRID:
                for s in ROOTED:
                    files = COMP.gen_rooted(s, k, m)
                    mods = fixture_modules(files)
                    static_edges = PREV.import_graph(files)[1]
                    d = COMP.write_fixture(tmp, s, k, m, '%s_k%d_m%d' % (s, k, m))
                    traced = trace_runtime_edges(s, k, m, d)
                    runtime_edges = traced['edges']
                    static_stats = analyze_edges(s, mods, static_edges, k, m)
                    runtime_stats = analyze_edges(s, mods, runtime_edges, k, m)
                    static_table[(s, k, m)] = static_stats
                    runtime_table[(s, k, m)] = runtime_stats
                    records[(s, k, m)] = dict(
                        static_edges=[list(e) for e in sorted(static_edges)],
                        runtime_edges=[list(e) for e in runtime_edges],
                        trace_ok=traced['ok'], trace_calls=traced['calls'],
                        static=static_stats, runtime=runtime_stats)
    return records, static_table, runtime_table


def check_formulas(table: Dict[Tuple[str, int, int], Dict[str, Any]],
                   formulas: Dict[str, Any]) -> Dict[str, Any]:
    """Compare measured (local, global) with the predicted formulas on every (k, m)."""
    mismatches = []
    for k, m, (s, formula) in product(K_GRID, M_GRID, list(formulas.items())):
        el, eg = formula(k, m)
        g = table[(s, k, m)]
        if abs(g['local'] - el) > 1e-9 or g['global_affected'] != eg:
            mismatches.append(dict(structure=s, k=k, m=m, local=g['local'], expected_local=el,
                                   global_affected=g['global_affected'], expected_global=eg))
    return dict(holds=not mismatches, mismatch_count=len(mismatches), mismatches=mismatches[:20])


def check_edge_equalities(records: Dict[Tuple[str, int, int], Dict[str, Any]]) -> Dict[str, Any]:
    """P2 and P3: compare runtime edge sets with static edge sets."""
    static_diffs = []
    for k, m, s in product(K_GRID, M_GRID, STATIC_IMPORT_STRUCTURES):
        r = records[(s, k, m)]
        if set(map(tuple, r['static_edges'])) != set(map(tuple, r['runtime_edges'])):
            static_diffs.append(dict(structure=s, k=k, m=m,
                                     missing=sorted(set(map(tuple, r['static_edges']))
                                                    - set(map(tuple, r['runtime_edges'])))[:10],
                                     extra=sorted(set(map(tuple, r['runtime_edges']))
                                                  - set(map(tuple, r['static_edges'])))[:10]))
    registry_diffs = []
    for k, m in product(K_GRID, M_GRID):
        r = records[('dip_registry_root', k, m)]
        static = set(map(tuple, r['static_edges']))
        expected = static | {('app', 'p%d' % i) for i in range(m)}
        runtime = set(map(tuple, r['runtime_edges']))
        if runtime != expected:
            registry_diffs.append(dict(k=k, m=m,
                                       missing=sorted(expected - runtime)[:10],
                                       extra=sorted(runtime - expected)[:10]))
    return dict(P2=not static_diffs, P2_mismatch_count=len(static_diffs), P2_mismatches=static_diffs[:20],
                P3=not registry_diffs, P3_mismatch_count=len(registry_diffs),
                P3_mismatches=registry_diffs[:20])


def evaluate(records: Dict[Tuple[str, int, int], Dict[str, Any]],
             static_table: Dict[Tuple[str, int, int], Dict[str, Any]],
             runtime_table: Dict[Tuple[str, int, int], Dict[str, Any]]) -> Dict[str, Any]:
    """Evaluate P1-P6 on the measured grid."""
    p1 = check_formulas(static_table, EDGE_FORMULAS)
    p4 = check_formulas(runtime_table, RUNTIME_EDGE_FORMULAS)
    edges = check_edge_equalities(records)
    rows_static_reg = COMP.threshold_rows(static_table, 'dip_registry_root', 'concrete_root',
                                          lambda k, m: 1 / (k + 2))
    rows_runtime_reg = COMP.threshold_rows(runtime_table, 'dip_registry_root', 'concrete_root',
                                           lambda k, m: 1 / (k + 1))
    rows_runtime_dip = COMP.threshold_rows(runtime_table, 'dip_root', 'concrete_root',
                                           lambda k, m: 1 / (k + 1))
    p5_independent = all(len(set(r['first_grid_r'] for r in rows_runtime_reg if r['k'] == k)) == 1
                         for k in K_GRID)
    ties_bad = 0
    for k, m, r in product(K_GRID, M_GRID, R_GRID):
        a = COMP.expected_affected(runtime_table[('dip_registry_root', k, m)], r)
        b = COMP.expected_affected(runtime_table[('dip_root', k, m)], r)
        if abs(a - b) > 1e-12:
            ties_bad += 1
    dom = dict(relay_lt_concrete=COMP.dominance_counts(runtime_table, 'relay_root', 'concrete_root'),
               over_lt_dip=COMP.dominance_counts(runtime_table, 'over_root', 'dip_root'),
               over_lt_registry=COMP.dominance_counts(runtime_table, 'over_root', 'dip_registry_root'),
               cells=len(K_GRID) * len(M_GRID) * len(R_GRID))
    return dict(
        P1=p1, P4=p4,
        P2=edges['P2'], P2_mismatch_count=edges['P2_mismatch_count'],
        P2_mismatches=edges['P2_mismatches'],
        P3=edges['P3'], P3_mismatch_count=edges['P3_mismatch_count'],
        P3_mismatches=edges['P3_mismatches'],
        P5=COMP.threshold_holds(rows_runtime_reg), P5_independent_of_m=p5_independent,
        P5_table=rows_runtime_reg,
        static_registry_table=rows_static_reg,
        runtime_dip_table=rows_runtime_dip,
        P6=(ties_bad == 0 and dom['relay_lt_concrete'] == 0 and dom['over_lt_dip'] == 0
            and dom['over_lt_registry'] == 0),
        P6_tie_mismatch_cells=ties_bad, dominance=dom,
    )


def stale_app_probe() -> Dict[str, Any]:
    """P7(a): check whether PREV.purge leaves 'app' and reuses it across fixtures."""
    with tempfile.TemporaryDirectory() as tmp:
        d_concrete = COMP.write_fixture(tmp, 'concrete_root', 2, 2, 'concrete_probe')
        d_dip = COMP.write_fixture(tmp, 'dip_root', 2, 2, 'dip_probe')
        reset_modules(fixture_modules(COMP.gen_rooted('concrete_root', 2, 2)))
        sys.path.insert(0, d_concrete)
        try:
            app1 = importlib.import_module('app')
        finally:
            sys.path.remove(d_concrete)
        PREV.purge()
        survives = 'app' in sys.modules
        sys.path.insert(0, d_dip)
        try:
            mods = COMP._load_modules('dip_root', 2, 2)
        finally:
            sys.path.remove(d_dip)
        same_object = app1 is mods['app']
        client_reloaded = mods['c0'] is not None and 'c0' in sys.modules
        reset_modules(fixture_modules(COMP.gen_rooted('dip_root', 2, 2)))
        return dict(app_survives_prev_purge=survives, reused_same_app_object=same_object,
                    client_reloaded=client_reloaded,
                    app_purged_by_ourname=bool(PREV.OURNAME('app')))


def behavior_check_purged(structure: str, k: int, m: int, dirpath: str) -> Tuple[bool, int]:
    """Reference behavior check after purging every fixture module including app."""
    assert structure in ROOTED and k >= 1 and m >= 1, 'bad structure or grid'
    mods_names = fixture_modules(COMP.gen_rooted(structure, k, m))
    reset_modules(mods_names)
    previous_bytecode = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    sys.path.insert(0, dirpath)
    try:
        mods = COMP._load_modules(structure, k, m)
        checks, ok = 0, True
        for i, x in product(range(m), range(-3, 11)):
            checks += 1
            ok = ok and mods['app'].compute(i, x) == COMP._result(i, x)
        for i, j, x in product(range(m), range(k), range(-3, 11)):
            checks += 1
            ok = ok and COMP._direct_result(structure, mods, i, j, x) == COMP._result(i, x)
        return ok, checks
    finally:
        sys.path.remove(dirpath)
        sys.dont_write_bytecode = previous_bytecode
        reset_modules(mods_names)


def measure_behavior_and_probes() -> Dict[str, Any]:
    """P7(b): purged behavior check at k=6,m=3 and k=1,m=1, plus the stale-app probe."""
    behavior = {}
    with tempfile.TemporaryDirectory() as tmp:
        for s in ROOTED:
            d = COMP.write_fixture(tmp, s, PRIMARY_K, PRIMARY_M)
            ok, checks = behavior_check_purged(s, PRIMARY_K, PRIMARY_M, d)
            behavior[s] = dict(ok=ok, checks=checks)
            d1 = COMP.write_fixture(tmp, s, 1, 1, s + '_k1_m1')
            ok1, checks1 = behavior_check_purged(s, 1, 1, d1)
            behavior[s + '_k1_m1'] = dict(ok=ok1, checks=checks1)
    return dict(behavior=behavior, stale_app_probe=stale_app_probe())


def primary_edges(records: Dict[Tuple[str, int, int], Dict[str, Any]]) -> Dict[str, Any]:
    """Edge lists at primary k=6, m=3 for every rooted structure."""
    rows = {}
    for s in ROOTED:
        r = records[(s, PRIMARY_K, PRIMARY_M)]
        rows[s] = dict(static_edges=r['static_edges'], runtime_edges=r['runtime_edges'],
                       static=r['static'], runtime=r['runtime'])
    return rows


def main() -> None:
    """Run the sealed harness and print the result JSON to stdout."""
    records, static_table, runtime_table = measure_grid()
    ev = evaluate(records, static_table, runtime_table)
    dyn = measure_behavior_and_probes()
    behavior = dyn['behavior']
    stale = dyn['stale_app_probe']
    p7 = ((not stale['app_purged_by_ourname']) and stale['app_survives_prev_purge']
          and stale['reused_same_app_object']
          and all(v['ok'] for v in behavior.values()))
    predictions = dict(
        P1=ev['P1']['holds'], P2=ev['P2'], P3=ev['P3'], P4=ev['P4']['holds'],
        P5=ev['P5'], P5_independent_of_m=ev['P5_independent_of_m'], P6=ev['P6'], P7=p7,
        trace_all_ok=all(r['trace_ok'] for r in records.values()),
        behavior_all_ok=all(v['ok'] for v in behavior.values()),
    )
    out = dict(
        python=sys.version.split()[0], runtime=sys.version,
        parameters=dict(k_grid=[min(K_GRID), max(K_GRID), len(K_GRID)], m_grid=M_GRID,
                        r_grid='0.00..1.00 step 0.01', primary=[PRIMARY_K, PRIMARY_M]),
        primary_k6_m3=primary_edges(records),
        behavior_check_purged=behavior,
        stale_app_probe=stale,
        formulas_static=ev['P1'],
        formulas_runtime=ev['P4'],
        thresholds=dict(static_registry_vs_concrete=ev['static_registry_table'],
                        runtime_registry_vs_concrete=ev['P5_table'],
                        runtime_dip_vs_concrete=ev['runtime_dip_table']),
        runtime_equivalence=dict(tie_mismatch_cells=ev['P6_tie_mismatch_cells'],
                                 dominance=ev['dominance']),
        predictions=predictions,
        observations=[
            "Under the runtime import graph the registry root gains exactly m dynamic edges app -> p_i; "
            "its local closure rises from 1 to 2 and its global closure stays k+m+2.",
            "Consequently dip_registry_root ties dip_root at every grid cell and its sign-flip threshold "
            "against concrete_root is r > 1/(k+1), not the static-model r > 1/(k+2): the codicil does "
            "not survive runtime dependency accounting.",
            "PREV.purge (OURNAME) does not remove module 'app'; df351fdf's behavior_check and runtime_ns "
            "after the first structure used a stale app object. With app purged, all five rooted "
            "structures still pass the reference behavior.",
            "Synthetic model: affected sets remain an import/dependency closure proxy, not observed "
            "maintainer edits; runtime edges are the union seen while exercising each provider once.",
        ],
    )
    print(json.dumps(out, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
