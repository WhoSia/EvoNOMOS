"""Interface coupling sign-flip — generated fixture and demand-sequence grid.

Run from this folder: python run.py > result.json
Standard library only. Structures: concrete, relay, dip, over (+ partitioned sensitivity).
Prints the result JSON to stdout.
"""
import ast, importlib, json, os, statistics, sys, tempfile, timeit

K_GRID = list(range(1, 33))
M_GRID = [1, 2, 3, 5]
R_GRID = [i / 100 for i in range(101)]
PRIMARY_K, PRIMARY_M = 6, 3
T_EVENTS = 100
STRUCTURES = ['concrete', 'relay', 'dip', 'over']
PROVIDER_RESULT = lambda i, x: (x * (i + 1)) % 97


def gen_files(structure, k, m):
    files = {}
    if structure in ('dip', 'over'):
        files['interface.py'] = (
            "class Service:\n"
            "    def compute(self, x):\n"
            "        raise NotImplementedError\n")
        for i in range(m):
            files['p%d.py' % i] = (
                "from interface import Service\n\n"
                "class Provider(Service):\n"
                "    def compute(self, x):\n"
                "        return (x * %d) %% 97\n\n"
                "def make():\n"
                "    return Provider()\n" % (i + 1))
    else:
        for i in range(m):
            files['p%d.py' % i] = (
                "def compute(x):\n"
                "    return (x * %d) %% 97\n" % (i + 1))

    if structure == 'concrete':
        imports = "\n".join("import p%d" % i for i in range(m))
        providers = ", ".join("p%d" % i for i in range(m)) + ("," if m == 1 else "")
        for j in range(k):
            files['c%d.py' % j] = (
                imports + "\n\n" +
                "_PROVIDERS = (%s)\n\n" % providers +
                "def compute(i, x):\n"
                "    return _PROVIDERS[i].compute(x)\n")
    elif structure == 'partitioned':
        for j in range(k):
            p = 'p%d' % (j % m)
            files['c%d.py' % j] = (
                "import %s\n\n" % p +
                "def compute(i, x):\n"
                "    return %s.compute(x)\n" % p)
    elif structure == 'relay':
        imports = "\n".join("import p%d" % i for i in range(m))
        providers = ", ".join("p%d" % i for i in range(m)) + ("," if m == 1 else "")
        files['interface.py'] = (
            imports + "\n\n" +
            "_PROVIDERS = (%s)\n\n" % providers +
            "def compute(i, x):\n"
            "    return _PROVIDERS[i].compute(x)\n")
        for j in range(k):
            files['c%d.py' % j] = (
                "import interface\n\n"
                "def compute(i, x):\n"
                "    return interface.compute(i, x)\n")
    elif structure == 'dip':
        for j in range(k):
            files['c%d.py' % j] = (
                "from interface import Service\n\n"
                "def compute(service: Service, x):\n"
                "    return service.compute(x)\n")
    elif structure == 'over':
        for j in range(k):
            files['a%d.py' % j] = (
                "from interface import Service\n\n"
                "class Adapter:\n"
                "    def __init__(self, service: Service):\n"
                "        self._service = service\n\n"
                "    def compute(self, x):\n"
                "        return self._service.compute(x)\n")
            files['c%d.py' % j] = (
                "from a%d import Adapter\n\n" % j +
                "def compute(adapter: Adapter, x):\n"
                "    return adapter.compute(x)\n")
    else:
        raise ValueError(structure)
    return files


def import_graph(files):
    mods = sorted(f[:-3] for f in files)
    modset = set(mods)
    edges = set()
    for fname, src in files.items():
        mod = fname[:-3]
        tree = ast.parse(src)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for a in node.names:
                    name = a.name.split('.')[0]
                    if name in modset:
                        edges.add((mod, name))
            elif isinstance(node, ast.ImportFrom) and node.module:
                name = node.module.split('.')[0]
                if name in modset:
                    edges.add((mod, name))
    return mods, sorted(edges)


def closure(mods, edges, seeds):
    rev = dict((m, set()) for m in mods)
    for a, b in edges:
        rev[b].add(a)
    seen = set(seeds)
    stack = list(seeds)
    while stack:
        x = stack.pop()
        for y in rev[x]:
            if y not in seen:
                seen.add(y)
                stack.append(y)
    return seen


def propagation_cost(mods, edges):
    adj = dict((m, set()) for m in mods)
    for a, b in edges:
        adj[a].add(b)
    total = 0
    for m in mods:
        seen = {m}
        stack = [m]
        while stack:
            x = stack.pop()
            for y in adj[x]:
                if y not in seen:
                    seen.add(y)
                    stack.append(y)
        total += len(seen)
    n = len(mods)
    return total / (n * n), total, n


def analyze(structure, k, m):
    files = gen_files(structure, k, m)
    mods, edges = import_graph(files)
    providers = ['p%d' % i for i in range(m)]
    locals_ = [len(closure(mods, edges, {p})) for p in providers]
    global_seeds = set(providers) | ({'interface'} if 'interface' in mods else set())
    pc, vis, n = propagation_cost(mods, edges)
    return dict(structure=structure, k=k, m=m, modules=n, edges=len(edges),
                source_lines=sum(s.count('\n') for s in files.values()),
                local=sum(locals_) / m, global_affected=len(closure(mods, edges, global_seeds)),
                pc=pc, visible_pairs=vis, provider_closures=locals_,
                edges_list=[list(e) for e in edges])


def expected_affected(g, r):
    return r * g['local'] + (1 - r) * g['global_affected']


OURNAME = lambda n: n == 'interface' or (len(n) > 1 and n[0] in 'pca' and n[1:].isdigit())


def purge():
    for name in list(sys.modules):
        if OURNAME(name):
            del sys.modules[name]
    importlib.invalidate_caches()


def load_structure(dirpath, k, m):
    purge()
    sys.path.insert(0, dirpath)
    try:
        mods = {}
        for i in range(m):
            mods['p%d' % i] = importlib.import_module('p%d' % i)
        for j in range(k):
            mods['c%d' % j] = importlib.import_module('c%d' % j)
        if os.path.exists(os.path.join(dirpath, 'a0.py')):
            for j in range(k):
                mods['a%d' % j] = importlib.import_module('a%d' % j)
        return mods
    finally:
        sys.path.remove(dirpath)


def behavior_check(structure, k, m, dirpath):
    mods = load_structure(dirpath, k, m)
    checks, ok = 0, True
    for i in range(m):
        for x in range(-3, 11):
            want = PROVIDER_RESULT(i, x)
            for j in range(min(k, 3)):
                if structure in ('concrete', 'relay'):
                    got = mods['c%d' % j].compute(i, x)
                elif structure == 'dip':
                    got = mods['c%d' % j].compute(mods['p%d' % i].make(), x)
                elif structure == 'over':
                    ad = mods['a%d' % j].Adapter(mods['p%d' % i].make())
                    got = mods['c%d' % j].compute(ad, x)
                else:
                    raise ValueError(structure)
                checks += 1
                ok = ok and (got == want)
    return ok, checks


def runtime_ns(structure, k, m, dirpath, number=50000, repeat=7):
    mods = load_structure(dirpath, k, m)
    c0 = mods['c0']
    if structure in ('concrete', 'relay'):
        fn = lambda: c0.compute(0, 7)
    elif structure == 'dip':
        prov = mods['p0'].make()
        fn = lambda: c0.compute(prov, 7)
    elif structure == 'over':
        ad = mods['a0'].Adapter(mods['p0'].make())
        fn = lambda: c0.compute(ad, 7)
    else:
        raise ValueError(structure)
    t = min(timeit.repeat(fn, number=number, repeat=repeat))
    return t * 1e9 / number


def first_r_dip_wins(a_concrete, a_dip):
    for r in R_GRID:
        if expected_affected(a_dip, r) < expected_affected(a_concrete, r) - 1e-12:
            return r
    return None


def total_with_setup(g, r, T=T_EVENTS):
    return T * expected_affected(g, r) + g['modules']


def first_r_total_wins(a_concrete, a_dip):
    for r in R_GRID:
        if total_with_setup(a_dip, r) < total_with_setup(a_concrete, r) - 1e-9:
            return r
    return None


def main():
    # 1. graph analysis over the whole grid
    G = {}
    for k in K_GRID:
        for m in M_GRID:
            for s in STRUCTURES:
                G[(s, k, m)] = analyze(s, k, m)
    for k in K_GRID:
        for m in (1, 3):
            G[('partitioned', k, m)] = analyze('partitioned', k, m)

    # P1 structure invariants
    formula_bad = []
    for k in K_GRID:
        for m in M_GRID:
            exp = {
                'concrete': (k + 1, k + m),
                'relay': (k + 2, k + m + 1),
                'dip': (1, k + m + 1),
                'over': (1, 2 * k + m + 1),
            }
            for s, (el, eg) in exp.items():
                g = G[(s, k, m)]
                if abs(g['local'] - el) > 1e-9 or g['global_affected'] != eg:
                    formula_bad.append(dict(structure=s, k=k, m=m, local=g['local'],
                                            expected_local=el, global_affected=g['global_affected'],
                                            expected_global=eg))
    P1 = len(formula_bad) == 0

    # P2 threshold table (concrete vs dip)
    thr = []
    for k in K_GRID:
        firsts = set()
        for m in M_GRID:
            fr = first_r_dip_wins(G[('concrete', k, m)], G[('dip', k, m)])
            firsts.add(fr)
            analytic = 1 / (k + 1)
            thr.append(dict(k=k, m=m, first_grid_r=fr, analytic=analytic,
                            abs_error=None if fr is None else abs(fr - analytic)))
    P2 = all(t['first_grid_r'] is not None and t['abs_error'] <= 0.0101 for t in thr)
    independent_of_m = all(
        len(set(t['first_grid_r'] for t in thr if t['k'] == k)) == 1 for k in K_GRID)

    # P3 dominance over the grid
    cells = 0
    relay_better = 0
    over_better = 0
    dip_better = 0
    for k in K_GRID:
        for m in M_GRID:
            for r in R_GRID:
                ec = expected_affected(G[('concrete', k, m)], r)
                er = expected_affected(G[('relay', k, m)], r)
                ed = expected_affected(G[('dip', k, m)], r)
                eo = expected_affected(G[('over', k, m)], r)
                cells += 1
                relay_better += er < ec - 1e-12
                over_better += eo < ed - 1e-12
                dip_better += ed < ec - 1e-12
    P3 = relay_better == 0 and over_better == 0

    # P4 MacCormack reproduction at k=6, m=3
    pc_primary = dict((s, G[(s, PRIMARY_K, PRIMARY_M)]['pc']) for s in STRUCTURES)
    P4 = (abs(pc_primary['concrete'] - 0.3333333333333333) < 1e-4 and
          abs(pc_primary['relay'] - 0.37) < 1e-4 and
          abs(pc_primary['dip'] - 0.19) < 1e-4)

    # k*(r) table
    k_star = []
    for r in (0.05, 0.10, 0.20, 0.25, 0.33):
        ks = None
        for k in K_GRID:
            if expected_affected(G[('dip', k, 3)], r) < expected_affected(G[('concrete', k, 3)], r) - 1e-12:
                ks = k
                break
        k_star.append(dict(r=r, k_star_grid=ks, k_star_analytic=int(1 / r - 1) + 1))

    # amortized setup T=100
    amort = []
    for k in K_GRID:
        for m in M_GRID:
            fr = first_r_total_wins(G[('concrete', k, m)], G[('dip', k, m)])
            analytic = (1 + 1 / T_EVENTS) / (k + 1)
            amort.append(dict(k=k, m=m, first_grid_r=fr, analytic=analytic,
                              abs_error=None if fr is None else abs(fr - analytic)))
    P_amort = all(a['first_grid_r'] is not None and a['abs_error'] <= 0.0101 for a in amort)

    # P6 partitioned sensitivity
    part = []
    for k in K_GRID:
        for m in (1, 3):
            gpart = G[('partitioned', k, m)]
            gdip = G[('dip', k, m)]
            fr = first_r_dip_wins(gpart, gdip)
            analytic = m / (k + m)
            part.append(dict(k=k, m=m, local=gpart['local'], global_affected=gpart['global_affected'],
                             first_grid_r=fr, analytic=analytic,
                             abs_error=None if fr is None else abs(fr - analytic)))
    P6 = all(p['first_grid_r'] is not None and p['abs_error'] <= 0.0101 for p in part)

    # behavior check + runtime on the primary fixture
    behavior = {}
    runtime = {}
    with tempfile.TemporaryDirectory() as tmp:
        for s in STRUCTURES:
            d = os.path.join(tmp, s)
            os.makedirs(d)
            for fname, src in gen_files(s, PRIMARY_K, PRIMARY_M).items():
                open(os.path.join(d, fname), 'w').write(src)
            ok, checks = behavior_check(s, PRIMARY_K, PRIMARY_M, d)
            behavior[s] = dict(ok=ok, checks=checks)
            runtime[s] = round(runtime_ns(s, PRIMARY_K, PRIMARY_M, d), 1)
        # also a tiny fixture check (k=1, m=1)
        for s in STRUCTURES:
            d = os.path.join(tmp, 'small_' + s)
            os.makedirs(d)
            for fname, src in gen_files(s, 1, 1).items():
                open(os.path.join(d, fname), 'w').write(src)
            ok, checks = behavior_check(s, 1, 1, d)
            behavior[s + '_k1_m1'] = dict(ok=ok, checks=checks)

    base = runtime['concrete']
    runtime_pct = dict((s, round((runtime[s] - base) / base * 100, 1)) for s in STRUCTURES)
    P5 = runtime['relay'] > base and runtime['over'] > runtime['relay'] and abs(runtime_pct['dip']) < 10.0

    primary_rows = {}
    for s in STRUCTURES:
        g = G[(s, PRIMARY_K, PRIMARY_M)]
        primary_rows[s] = dict(modules=g['modules'], edges=g['edges'], source_lines=g['source_lines'],
                               local=g['local'], global_affected=g['global_affected'], pc=g['pc'])

    observations = []
    observations.append(
        "PC is not monotone in change cost: over-abstraction has the lowest PC (%.4f) at k=6,m=3 while its "
        "global affected set is %d files versus %d for dip and its runtime is highest."
        % (pc_primary['over'], G[('over', 6, 3)]['global_affected'],
           G[('dip', 6, 3)]['global_affected']))
    observations.append(
        "Relay interface is strictly dominated by concrete coupling at every grid point (it adds one affected "
        "file per event); an interface pays only when it inverts the dependency direction (dip) or absorbs "
        "provider variation for many clients.")
    observations.append(
        "Synthetic model: affected sets come from the generated fixture's static import closure, not observed "
        "maintainer edits; runtime measured on this machine's CPython.")

    out = dict(
        runtime=sys.version, python=sys.version.split()[0],
        parameters=dict(k_grid=[min(K_GRID), max(K_GRID), len(K_GRID)], m_grid=M_GRID,
                        r_grid='0.00..1.00 step 0.01', primary=[PRIMARY_K, PRIMARY_M],
                        T_events=T_EVENTS),
        behavior_check=behavior,
        primary=dict(k=PRIMARY_K, m=PRIMARY_M, structures=primary_rows,
                     threshold_r_star_dip_vs_concrete=1 / (PRIMARY_K + 1),
                     runtime_ns=runtime, runtime_over_concrete_pct=runtime_pct),
        grid=dict(P1_formulas_hold=P1, P1_formula_mismatches=formula_bad[:10],
                  P2_threshold_holds=P2, P2_independent_of_m=independent_of_m,
                  threshold_table=thr,
                  dominance=dict(total_cells=cells, relay_strictly_better_than_concrete=relay_better,
                                 over_strictly_better_than_dip=over_better,
                                 dip_strictly_better_than_concrete_cells=dip_better),
                  k_star_by_r=k_star),
        amortized_T100=dict(holds=P_amort, table=amort),
        partitioned_sensitivity=dict(P6_holds=P6, table=part),
        predictions=dict(P1=P1, P2=P2, P2_independent_of_m=independent_of_m, P3=P3, P4=P4, P5=P5, P6=P6,
                         amortized=P_amort),
        observations=observations,
    )
    print(json.dumps(out, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
