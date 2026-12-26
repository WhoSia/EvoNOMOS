"""Composition-root boundary of the interface-coupling sign flip.

Run from this folder: python3 run.py > result.json
Standard library only. The no-root baseline fixtures come from the sealed
2026-12-25 interface_coupling_signflip harness (imported, not copied).
Protocol: protocol.txt (sealed before this harness existed).
"""
from __future__ import annotations

import importlib
import importlib.util
import json
import os
import pathlib
import sys
import tempfile
import timeit
from itertools import product
from typing import Any, Dict, List, Optional, Tuple

K_GRID = list(range(1, 33))
M_GRID = [1, 2, 3, 5]
R_GRID = [i / 100 for i in range(101)]
PRIMARY_K, PRIMARY_M = 6, 3
T_EVENTS = 100
GRID_STEP = 0.0101
ROOTED = ('concrete_root', 'relay_root', 'dip_root', 'dip_registry_root', 'over_root')
BASELINE = ('concrete', 'relay', 'dip', 'over')
SERVICE_BASE = "class Service:\n    def compute(self, x):\n        raise NotImplementedError\n"
PER_CLIENT_BODY = "def compute(service: Service, x):\n    return service.compute(x)\n"


def _result(i: int, x: int) -> int:
    """Reference observable result of provider i for input x."""
    return (x * (i + 1)) % 97


def load_previous() -> Any:
    """Load the sealed 2026-12-25 harness from the sibling folder.

    Pre: ../interface_coupling_signflip/run.py exists.
    Post: returns that module (gen_files, import_graph, closure, purge reused as-is).
    """
    path = pathlib.Path(__file__).resolve().parent.parent / 'interface_coupling_signflip' / 'run.py'
    assert path.is_file(), 'missing sibling harness: %s' % path
    spec = importlib.util.spec_from_file_location('interface_coupling_signflip_run', path)
    assert spec is not None and spec.loader is not None, 'cannot load %s' % path
    mod = importlib.util.module_from_spec(spec)
    previous_bytecode = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(mod)
    finally:
        sys.dont_write_bytecode = previous_bytecode
    return mod


PREV = load_previous()


def _provider_plain(i: int) -> str:
    """Plain provider module p{i}: compute(x) = (x * (i+1)) % 97."""
    return "def compute(x):\n    return (x * %d) %% 97\n" % (i + 1)


def _provider_service(i: int) -> str:
    """Service-subclass provider module p{i} with make()."""
    return ("from interface import Service\n\n\nclass Provider(Service):\n"
            "    def compute(self, x):\n        return (x * %d) %% 97\n\n\n"
            "def make():\n    return Provider()\n" % (i + 1))


def _provider_registry(i: int) -> str:
    """Service-subclass provider module p{i} that registers itself at import time."""
    return ("from interface import Service, register\n\n\nclass Provider(Service):\n"
            "    def compute(self, x):\n        return (x * %d) %% 97\n\n\n"
            "register(%d, Provider)\n" % (i + 1, i))


def _tuple_of(names: List[str]) -> str:
    """Python tuple literal text of module names."""
    return ", ".join(names) + ("," if len(names) == 1 else "")


def _imports(names: List[str]) -> str:
    """One 'import name' line per module name."""
    return "".join('import %s\n' % name for name in names)


def gen_concrete_root(k: int, m: int) -> Dict[str, str]:
    """concrete_root fixture: clients import all providers; app imports the clients."""
    assert k >= 1 and m >= 1, 'k and m must be positive'
    names = ['p%d' % i for i in range(m)]
    files = {name + '.py': _provider_plain(i) for i, name in enumerate(names)}
    for j in range(k):
        files['c%d.py' % j] = ("import p0\n" if m == 1 else "\n".join('import %s' % n for n in names)) + \
            "\n\n_PROVIDERS = (%s)\n\n" % _tuple_of(names) + \
            "def compute(i, x):\n    return _PROVIDERS[i].compute(x)\n"
    files['app.py'] = _imports(['c%d' % j for j in range(k)]) + \
        "\ndef compute(i, x):\n    return c0.compute(i, x)\n"
    return files


def gen_relay_root(k: int, m: int) -> Dict[str, str]:
    """relay_root fixture: interface dispatches to providers; app imports the clients."""
    assert k >= 1 and m >= 1, 'k and m must be positive'
    names = ['p%d' % i for i in range(m)]
    files = {name + '.py': _provider_plain(i) for i, name in enumerate(names)}
    files['interface.py'] = _imports(names) + "\n\n_PROVIDERS = (%s)\n\n" % _tuple_of(names) + \
        "def compute(i, x):\n    return _PROVIDERS[i].compute(x)\n"
    for j in range(k):
        files['c%d.py' % j] = "import interface\n\n\ndef compute(i, x):\n    return interface.compute(i, x)\n"
    files['app.py'] = _imports(['c%d' % j for j in range(k)]) + \
        "\ndef compute(i, x):\n    return c0.compute(i, x)\n"
    return files


def gen_dip_root(k: int, m: int) -> Dict[str, str]:
    """dip_root fixture: app directly builds provider i, interface and clients are decoupled."""
    assert k >= 1 and m >= 1, 'k and m must be positive'
    names = ['p%d' % i for i in range(m)]
    files = {'interface.py': SERVICE_BASE}
    files.update({name + '.py': _provider_service(i) for i, name in enumerate(names)})
    for j in range(k):
        files['c%d.py' % j] = "from interface import Service\n\n\n" + PER_CLIENT_BODY
    files['app.py'] = _imports(['interface'] + names + ['c%d' % j for j in range(k)]) + \
        "\n_PROVIDERS = (%s)\n\n" % _tuple_of(names) + \
        "def compute(i, x):\n    return c0.compute(_PROVIDERS[i].make(), x)\n"
    return files


def gen_dip_registry_root(k: int, m: int) -> Dict[str, str]:
    """dip_registry_root fixture: app loads provider i by name; interface holds _REGISTRY."""
    assert k >= 1 and m >= 1, 'k and m must be positive'
    names = ['p%d' % i for i in range(m)]
    files = {'interface.py': SERVICE_BASE + "\n\n_REGISTRY = {}\n\n\ndef register(i, cls):\n    _REGISTRY[i] = cls\n\n\n"
             "def make(i):\n    return _REGISTRY[i]()\n"}
    files.update({name + '.py': _provider_registry(i) for i, name in enumerate(names)})
    for j in range(k):
        files['c%d.py' % j] = "from interface import Service\n\n\n" + PER_CLIENT_BODY
    files['app.py'] = "import importlib\n\nimport interface\n" + _imports(['c%d' % j for j in range(k)]) + \
        "\n_LOADED = {}\n\n\ndef _provider(i):\n    if i not in _LOADED:\n" \
        "        importlib.import_module('p%d' % i)\n        _LOADED[i] = True\n" \
        "    return interface.make(i)\n\n\ndef compute(i, x):\n    return c0.compute(_provider(i), x)\n"
    return files


def gen_over_root(k: int, m: int) -> Dict[str, str]:
    """over_root fixture: per-client adapter a{j} wraps the injected service."""
    assert k >= 1 and m >= 1, 'k and m must be positive'
    names = ['p%d' % i for i in range(m)]
    files = {'interface.py': SERVICE_BASE}
    files.update({name + '.py': _provider_service(i) for i, name in enumerate(names)})
    for j in range(k):
        files['a%d.py' % j] = ("from interface import Service\n\n\nclass Adapter:\n"
                               "    def __init__(self, service: Service):\n        self._service = service\n\n"
                               "    def compute(self, x):\n        return self._service.compute(x)\n")
        files['c%d.py' % j] = ("from a%d import Adapter\n\n\ndef compute(adapter: Adapter, x):\n"
                               "    return adapter.compute(x)\n" % j)
    files['app.py'] = _imports(['interface'] + names + ['a%d' % j for j in range(k)] +
                               ['c%d' % j for j in range(k)]) + \
        "\n_PROVIDERS = (%s)\n\n" % _tuple_of(names) + \
        "def compute(i, x):\n    return c0.compute(a0.Adapter(_PROVIDERS[i].make()), x)\n"
    return files


ROOTED_GENERATORS = {
    'concrete_root': gen_concrete_root,
    'relay_root': gen_relay_root,
    'dip_root': gen_dip_root,
    'dip_registry_root': gen_dip_registry_root,
    'over_root': gen_over_root,
}


def gen_rooted(structure: str, k: int, m: int) -> Dict[str, str]:
    """Return {filename: source} for one rooted structure at (k, m)."""
    assert structure in ROOTED_GENERATORS and k >= 1 and m >= 1, 'unknown structure or bad k, m'
    return ROOTED_GENERATORS[structure](k, m)


def analyze(structure: str, files: Dict[str, str], k: int, m: int) -> Dict[str, Any]:
    """Measure closures, propagation cost and size of one generated fixture.

    Pre: files has providers p0..p{m-1}.
    Post: dict with local (mean provider closure), global_affected, modules, edges, pc, source_lines.
    """
    mods, edges = PREV.import_graph(files)
    providers = ['p%d' % i for i in range(m)]
    local_closures = [len(PREV.closure(mods, edges, {p})) for p in providers]
    global_seeds = set(providers) | ({'interface'} if 'interface' in mods else set())
    global_affected = len(PREV.closure(mods, edges, global_seeds))
    total = sum(len(PREV.closure(mods, edges, {x})) for x in mods)
    n = len(mods)
    return dict(structure=structure, k=k, m=m, modules=n, edges=len(edges),
                source_lines=sum(s.count('\n') for s in files.values()),
                local=sum(local_closures) / m, global_affected=global_affected,
                pc=total / (n * n), provider_closures=local_closures)


def build_graph_table() -> Dict[Tuple[str, int, int], Dict[str, Any]]:
    """Measure every rooted structure and the no-root baseline on the whole (k, m) grid."""
    table = {}
    for k in K_GRID:
        for m in M_GRID:
            for s in ROOTED:
                table[(s, k, m)] = analyze(s, gen_rooted(s, k, m), k, m)
            for s in BASELINE:
                table[(s, k, m)] = analyze(s, PREV.gen_files(s, k, m), k, m)
    return table


def expected_affected(g: Dict[str, Any], r: float) -> float:
    """Expected affected-file count E(r) = r * local + (1 - r) * global."""
    return r * g['local'] + (1 - r) * g['global_affected']


def first_r_better(a: Dict[str, Any], b: Dict[str, Any]) -> Optional[float]:
    """First grid r where structure a is strictly cheaper than b (None if it never is)."""
    for r in R_GRID:
        if expected_affected(a, r) < expected_affected(b, r) - 1e-12:
            return r
    return None


def check_formulas(table: Dict[Tuple[str, int, int], Dict[str, Any]]) -> Dict[str, Any]:
    """P1: compare measured rooted closures with the predicted formulas on every (k, m)."""
    expected = {
        'concrete_root': lambda k, m: (k + 2, k + m + 1),
        'relay_root': lambda k, m: (k + 3, k + m + 2),
        'dip_root': lambda k, m: (2, k + m + 2),
        'dip_registry_root': lambda k, m: (1, k + m + 2),
        'over_root': lambda k, m: (2, 2 * k + m + 2),
    }
    mismatches = []
    cases = list(expected.items())
    for k, m, (s, formula) in product(K_GRID, M_GRID, cases):
        el, eg = formula(k, m)
        g = table[(s, k, m)]
        if abs(g['local'] - el) > 1e-9 or g['global_affected'] != eg:
            mismatches.append(dict(structure=s, k=k, m=m, local=g['local'], expected_local=el,
                                   global_affected=g['global_affected'], expected_global=eg))
    return dict(holds=not mismatches, mismatch_count=len(mismatches), mismatches=mismatches[:20])


def threshold_rows(table: Dict[Tuple[str, int, int], Dict[str, Any]], left: str, right: str,
                   analytic: Any) -> List[Dict[str, Any]]:
    """First grid r where `left` beats `right` for every (k, m), against an analytic threshold."""
    rows = []
    for k in K_GRID:
        for m in M_GRID:
            fr = first_r_better(table[(left, k, m)], table[(right, k, m)])
            a = analytic(k, m)
            rows.append(dict(k=k, m=m, first_grid_r=fr, analytic=a,
                             abs_error=None if fr is None else abs(fr - a)))
    return rows


def threshold_holds(rows: List[Dict[str, Any]]) -> bool:
    """True if every row's first grid r is within one grid step of its analytic threshold."""
    return all(r['first_grid_r'] is not None and r['abs_error'] <= GRID_STEP for r in rows)


def dominance_counts(table: Dict[Tuple[str, int, int], Dict[str, Any]], left: str, right: str) -> int:
    """Number of (k, m, r) grid cells where `left` is strictly cheaper than `right`."""
    hits = 0
    for k, m, r in product(K_GRID, M_GRID, R_GRID):
        a, b = table[(left, k, m)], table[(right, k, m)]
        hits += expected_affected(a, r) < expected_affected(b, r) - 1e-12
    return hits


def amortized_rows(table: Dict[Tuple[str, int, int], Dict[str, Any]], left: str, right: str,
                   t_events: int = T_EVENTS) -> List[Dict[str, Any]]:
    """First grid r where T*E + module count is smaller for `left`, against analytic(k) = (1+1/T)/(k+1)."""
    rows = []
    for k, m in product(K_GRID, M_GRID):
        a, b = table[(left, k, m)], table[(right, k, m)]
        fr = next((r for r in R_GRID if t_events * expected_affected(a, r) + a['modules']
                   < t_events * expected_affected(b, r) + b['modules'] - 1e-6), None)
        analytic = (1 + 1 / t_events) / (k + 1)
        rows.append(dict(k=k, m=m, first_grid_r=fr, analytic=analytic,
                         abs_error=None if fr is None else abs(fr - analytic)))
    return rows


def _load_modules(structure: str, k: int, m: int) -> Dict[str, Any]:
    """Import one rooted fixture from sys.path (caller owns purge and sys.path)."""
    mods = {'app': importlib.import_module('app')}
    for j in range(k):
        mods['c%d' % j] = importlib.import_module('c%d' % j)
    if structure != 'concrete_root':
        mods['interface'] = importlib.import_module('interface')
    if structure != 'dip_registry_root':
        for i in range(m):
            mods['p%d' % i] = importlib.import_module('p%d' % i)
    if structure == 'over_root':
        for j in range(k):
            mods['a%d' % j] = importlib.import_module('a%d' % j)
    return mods


def _direct_result(structure: str, mods: Dict[str, Any], i: int, j: int, x: int) -> Any:
    """Call client c{j} directly with provider i and return the observed result."""
    if structure in ('concrete_root', 'relay_root'):
        return mods['c%d' % j].compute(i, x)
    if structure == 'dip_root':
        return mods['c%d' % j].compute(mods['p%d' % i].make(), x)
    if structure == 'dip_registry_root':
        importlib.import_module('p%d' % i)
        return mods['c%d' % j].compute(mods['interface'].make(i), x)
    if structure == 'over_root':
        adapter = mods['a%d' % j].Adapter(mods['p%d' % i].make())
        return mods['c%d' % j].compute(adapter, x)
    raise ValueError('unknown structure: %s' % structure)


def behavior_check(structure: str, k: int, m: int, dirpath: str) -> Tuple[bool, int]:
    """Execute the fixture via app and via every client; all results must equal the reference."""
    assert k >= 1 and m >= 1, 'bad k, m'
    PREV.purge()
    sys.path.insert(0, dirpath)
    try:
        mods = _load_modules(structure, k, m)
        checks, ok = 0, True
        for i, x in product(range(m), range(-3, 11)):
            checks += 1
            ok = ok and mods['app'].compute(i, x) == _result(i, x)
        for i, j, x in product(range(m), range(k), range(-3, 11)):
            checks += 1
            ok = ok and _direct_result(structure, mods, i, j, x) == _result(i, x)
        return ok, checks
    finally:
        sys.path.remove(dirpath)
        PREV.purge()


def runtime_ns(structure: str, k: int, m: int, dirpath: str,
               number: int = 50000, repeat: int = 7) -> float:
    """Minimum ns per app.compute(0, 7) call over `repeat` timeit runs of `number` calls."""
    assert number >= 1 and repeat >= 1, 'bad timeit budget'
    PREV.purge()
    sys.path.insert(0, dirpath)
    try:
        app = _load_modules(structure, k, m)['app']
        app.compute(0, 7)
        best = min(timeit.repeat(lambda: app.compute(0, 7), number=number, repeat=repeat))
        return best * 1e9 / number
    finally:
        sys.path.remove(dirpath)
        PREV.purge()


def write_fixture(root: str, structure: str, k: int, m: int, name: Optional[str] = None) -> str:
    """Write one rooted fixture under root/<name or structure> and return its directory."""
    d = os.path.join(root, name or structure)
    os.makedirs(d, exist_ok=True)
    for fname, src in gen_rooted(structure, k, m).items():
        with open(os.path.join(d, fname), 'w', encoding='utf-8') as fh:
            fh.write(src)
    return d


def measure_dynamic() -> Tuple[Dict[str, Any], Dict[str, float]]:
    """Behavioral equivalence (k=6,m=3 and k=1,m=1) plus rooted runtime at the primary grid point."""
    behavior, runtime = {}, {}
    with tempfile.TemporaryDirectory() as tmp:
        for s in ROOTED:
            d = write_fixture(tmp, s, PRIMARY_K, PRIMARY_M)
            ok, checks = behavior_check(s, PRIMARY_K, PRIMARY_M, d)
            behavior[s] = dict(ok=ok, checks=checks)
            runtime[s] = round(runtime_ns(s, PRIMARY_K, PRIMARY_M, d), 1)
        for s in ROOTED:
            d = write_fixture(tmp, s, 1, 1, s + '_k1_m1')
            ok, checks = behavior_check(s, 1, 1, d)
            behavior[s + '_k1_m1'] = dict(ok=ok, checks=checks)
    return behavior, runtime


def primary_rows(table: Dict[Tuple[str, int, int], Dict[str, Any]]) -> Dict[str, Any]:
    """Module counts, closures and PC of the rooted fixtures at k=6, m=3."""
    rows = {}
    for s in ROOTED:
        g = table[(s, PRIMARY_K, PRIMARY_M)]
        rows[s] = dict(modules=g['modules'], edges=g['edges'], source_lines=g['source_lines'],
                       local=g['local'], global_affected=g['global_affected'], pc=g['pc'])
    return rows


def evaluate(table: Dict[Tuple[str, int, int], Dict[str, Any]]) -> Dict[str, Any]:
    """Evaluate predictions P1-P7 on the graph table and return their evidence."""
    p1 = check_formulas(table)
    rows_p2 = threshold_rows(table, 'dip_root', 'concrete_root', lambda k, m: 1 / (k + 1))
    rows_p3 = threshold_rows(table, 'dip_registry_root', 'concrete_root', lambda k, m: 1 / (k + 2))
    rows_p4 = threshold_rows(table, 'dip_root', 'concrete', lambda k, m: 2 / (k + 1))
    rows_p4_k_ge_2 = [r for r in rows_p4 if r['k'] >= 2]
    p4_k1_ok = rows_p4[0]['first_grid_r'] is None
    rows_p6 = amortized_rows(table, 'dip_root', 'concrete_root')
    rows_p7 = threshold_rows(table, 'dip', 'concrete', lambda k, m: 1 / (k + 1))
    p2_independent = all(len(set(r['first_grid_r'] for r in rows_p2 if r['k'] == k)) == 1 for k in K_GRID)
    return dict(
        P1=p1['holds'], P1_detail=p1,
        P2=threshold_holds(rows_p2), P2_independent_of_m=p2_independent, P2_table=rows_p2,
        P3=threshold_holds(rows_p3), P3_table=rows_p3,
        P4=threshold_holds(rows_p4_k_ge_2) and p4_k1_ok, P4_k1_no_strict_win=p4_k1_ok, P4_table=rows_p4,
        P6=threshold_holds(rows_p6), P6_table=rows_p6,
        P7=threshold_holds(rows_p7), P7_table=rows_p7,
        dominance_rooted=dict(
            relay_root_lt_concrete_root=dominance_counts(table, 'relay_root', 'concrete_root'),
            over_root_lt_dip_root=dominance_counts(table, 'over_root', 'dip_root'),
            over_root_lt_dip_registry_root=dominance_counts(table, 'over_root', 'dip_registry_root'),
            cells=len(K_GRID) * len(M_GRID) * len(R_GRID)),
        dominance_baseline=dict(
            relay_lt_concrete=dominance_counts(table, 'relay', 'concrete'),
            over_lt_dip=dominance_counts(table, 'over', 'dip')),
    )


def main() -> None:
    """Run the sealed harness and print the result JSON to stdout."""
    table = build_graph_table()
    ev = evaluate(table)
    behavior, runtime = measure_dynamic()
    base = runtime['concrete_root']
    runtime_pct = {s: round((runtime[s] - base) / base * 100, 1) for s in ROOTED}
    dominance = ev['dominance_rooted']
    dominance_b = ev['dominance_baseline']
    P5 = (dominance['relay_root_lt_concrete_root'] == 0 and dominance['over_root_lt_dip_root'] == 0
          and dominance['over_root_lt_dip_registry_root'] == 0)
    P7_dom = dominance_b['relay_lt_concrete'] == 0 and dominance_b['over_lt_dip'] == 0
    predictions = dict(P1=ev['P1'], P2=ev['P2'], P2_independent_of_m=ev['P2_independent_of_m'],
                       P3=ev['P3'], P4=ev['P4'], P5=P5, P6=ev['P6'], P7=ev['P7'] and P7_dom,
                       behavior_all_ok=all(v['ok'] for v in behavior.values()))
    out = dict(
        python=sys.version.split()[0], runtime=sys.version,
        parameters=dict(k_grid=[min(K_GRID), max(K_GRID), len(K_GRID)], m_grid=M_GRID,
                        r_grid='0.00..1.00 step 0.01', primary=[PRIMARY_K, PRIMARY_M], T_events=T_EVENTS),
        behavior_check=behavior,
        rooted_primary_k6_m3=primary_rows(table),
        runtime_ns_rooted_primary=runtime, runtime_over_concrete_pct=runtime_pct,
        formulas=ev['P1_detail'],
        thresholds=dict(P2_table=ev['P2_table'], P3_table=ev['P3_table'], P4_table=ev['P4_table'],
                        P6_amortized_table=ev['P6_table'], P7_baseline_table=ev['P7_table']),
        dominance=dict(rooted=dominance, baseline=dominance_b),
        predictions=predictions,
        observations=[
            "Symmetric composition root: concrete_root local k+2 vs dip_root local 2 and global k+m+1 vs k+m+2, "
            "so the dip-vs-concrete sign flip keeps the 2026-12-25 threshold r > 1/(k+1) exactly.",
            "The previous protocol's 'about 1/k' caveat holds only under asymmetric accounting (root counted in "
            "dip only): dip_root then beats the no-root concrete structure iff r > 2/(k+1).",
            "A registry root that does not import the concrete providers (dip_registry_root) lowers the "
            "threshold to r > 1/(k+2) in the static import model; its runtime import is not a static edge.",
            "Synthetic model: affected sets come from the generated fixture's static import closure, not "
            "observed maintainer edits; runtime measured on this machine's CPython.",
        ],
    )
    print(json.dumps(out, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
