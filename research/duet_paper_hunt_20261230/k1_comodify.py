"""K1 kill-gate: realized co-modification of static importers after provider-only changes.

Usage: python3 -I k1_comodify.py REPO_DIR [REPO_DIR ...] > k1_result.json
Protocol: PROTOCOL_K1.md (sealed before the first run). Standard library only.
"""
import ast
import json
import math
import random
import subprocess
import sys
import time

WINDOW = 1500
SEED = 20261230
BOOT = 2000


def git(repo, *args):
    return subprocess.run(["git", "-C", repo, *args], check=True, capture_output=True,
                          text=True, errors="replace").stdout


class Blobs:
    def __init__(self, repo):
        self.p = subprocess.Popen(["git", "-C", repo, "cat-file", "--batch"],
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        self.cache = {}

    def info(self, sha):
        if sha not in self.cache:
            self.p.stdin.write(sha.encode() + b"\n")
            self.p.stdin.flush()
            header = self.p.stdout.readline().split()
            size = int(header[2])
            data = self.p.stdout.read(size)
            self.p.stdout.read(1)
            self.cache[sha] = parse(data)
        return self.cache[sha]


def modname(path):
    p = path[4:] if path.startswith("src/") else path
    p = p[:-3].replace("/", ".")
    if p.endswith(".__init__"):
        p = p[: -len(".__init__")]
    return p


def is_test(path):
    parts = path.split("/")
    name = parts[-1]
    return (any(s in ("tests", "test", "testing") for s in parts[:-1]) or name.startswith("test_")
            or name.endswith("_test.py") or name == "conftest.py")


def dotted(node):
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        inner = dotted(node.value)
        return inner + "." + node.attr if inner else None
    if isinstance(node, ast.Subscript):
        return dotted(node.value)
    return None


def is_abstract_method(fn):
    for d in fn.decorator_list:
        name = dotted(d.func if isinstance(d, ast.Call) else d) or ""
        if name.split(".")[-1] == "abstractmethod":
            return True
    body = fn.body
    if body and isinstance(body[0], ast.Expr) and isinstance(getattr(body[0], "value", None), ast.Constant) \
            and isinstance(body[0].value.value, str):
        body = body[1:]
    if len(body) == 1 and isinstance(body[0], ast.Raise) and body[0].exc is not None:
        exc = body[0].exc.func if isinstance(body[0].exc, ast.Call) else body[0].exc
        return (dotted(exc) or "").split(".")[-1] == "NotImplementedError"
    return False


def sig(fn, qual):
    a = fn.args
    return (qual, tuple(x.arg for x in a.posonlyargs), tuple(x.arg for x in a.args),
            tuple(x.arg for x in a.kwonlyargs), a.vararg.arg if a.vararg else None,
            a.kwarg.arg if a.kwarg else None, len(a.defaults), sum(d is not None for d in a.kw_defaults))


def parse(data):
    try:
        tree = ast.parse(data)
    except (SyntaxError, ValueError):
        return None
    imports, ifaces, classes, sigs = [], set(), [], set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                imports.append(("import", a.name, a.asname, 0))
        elif isinstance(node, ast.ImportFrom):
            for a in node.names:
                imports.append(("from", node.module or "", (a.name, a.asname), node.level))
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            bases = [dotted(b) for b in node.bases]
            bases = [b for b in bases if b]
            classes.append((node.name, bases))
            if any(b.split(".")[-1] in ("Protocol", "ABC") for b in bases) or any(
                    isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef)) and is_abstract_method(f)
                    for f in node.body):
                ifaces.add(node.name)
            if not node.name.startswith("_"):
                sigs.add(("class", node.name, tuple(bases)))
                for f in node.body:
                    if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef)) and (
                            not f.name.startswith("_") or f.name == "__init__"):
                        sigs.add(sig(f, node.name + "." + f.name))
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and not node.name.startswith("_"):
            sigs.add(sig(node, node.name))
    return {"imports": imports, "ifaces": ifaces, "classes": classes, "sigs": frozenset(sigs)}


def absolute(cur_mod, is_pkg, module, level):
    if level == 0:
        return module
    base = cur_mod.split(".") if is_pkg else cur_mod.split(".")[:-1]
    if level > 1:
        base = base[: len(base) - (level - 1)] if level - 1 <= len(base) else []
    return ".".join([*base, module] if module else base)


def tree_files(repo, rev):
    out = {}
    for line in git(repo, "ls-tree", "-r", rev).splitlines():
        meta, path = line.split("\t", 1)
        if path.endswith(".py"):
            out[path] = meta.split()[2]
    return out


def snapshot(repo, blobs, rev):
    files = tree_files(repo, rev)
    mods = {}
    for path in files:
        mods.setdefault(modname(path), path)
    info = {p: blobs.info(s) for p, s in files.items()}
    importers = {}  # path -> set of importer paths
    resolved_from = {}  # path -> {local name: (target module path, original name)}
    for path, inf in info.items():
        if inf is None:
            continue
        cur = modname(path)
        pkg = path.endswith("__init__.py")
        local = {}
        for kind, module, names, level in inf["imports"]:
            if kind == "import":
                tgt = mods.get(module)
                if tgt and tgt != path:
                    importers.setdefault(tgt, set()).add(path)
                    local[names or module] = (tgt, None)
            else:
                base = absolute(cur, pkg, module, level)
                name, asname = names
                sub = mods.get(base + "." + name if base else name)
                if sub and sub != path:
                    importers.setdefault(sub, set()).add(path)
                    local[asname or name] = (sub, None)
                elif base in mods and mods[base] != path:
                    importers.setdefault(mods[base], set()).add(path)
                    local[asname or name] = (mods[base], name)
        resolved_from[path] = local
    impl_of = {}  # implementation path -> set of interface paths
    for path, inf in info.items():
        if inf is None:
            continue
        local = resolved_from[path]
        for _, bases in inf["classes"]:
            for b in bases:
                head, _, rest = b.partition(".")
                if head not in local:
                    continue
                tgt, orig = local[head]
                cls = orig if (orig and not rest) else (rest if (orig is None and rest and "." not in rest)
                                                        else None)
                if cls and info.get(tgt) and cls in info[tgt]["ifaces"] and tgt != path:
                    impl_of.setdefault(path, set()).add(tgt)
    return info, importers, impl_of


def wilson(k, n, z=1.96):
    if n == 0:
        return (None, None, None)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (p, c - h, c + h)


def run_repo(repo):
    blobs = Blobs(repo)
    commits = git(repo, "rev-list", "--first-parent", "--no-merges", f"--max-count={WINDOW}", "HEAD").split()
    events, scanned = [], 0
    for c in commits:
        parents = git(repo, "rev-list", "--parents", "-n", "1", c).split()[1:]
        if not parents:
            continue
        p = parents[0]
        changed = {}
        for line in git(repo, "diff", "--name-status", "--no-renames", p, c).splitlines():
            st, path = line.split("\t", 1)
            changed[path] = st
        cand = [x for x, st in changed.items() if st == "M" and x.endswith(".py")]
        if not cand:
            continue
        scanned += 1
        info, importers, impl_of = snapshot(repo, blobs, p)
        after = None
        for f in cand:
            if f not in impl_of or any(g in changed for g in impl_of[f]):
                continue
            if after is None:
                after = tree_files(repo, c)
            new = blobs.info(after[f]) if f in after else None
            if info.get(f) is None or new is None or new["sigs"] != info[f]["sigs"]:
                continue
            imps = importers.get(f, set())
            clients = sorted(x for x in imps if not is_test(x))
            tests = sorted(x for x in imps if is_test(x))
            if not clients:
                continue
            pool = sorted(x for x in info if x != f and x not in imps and not is_test(x))
            events.append({"commit": c, "module": f, "interfaces": sorted(impl_of[f]),
                           "clients": clients, "co_clients": [x for x in clients if x in changed],
                           "tests": tests, "co_tests": [x for x in tests if x in changed],
                           "pool": pool, "changed": sorted(changed)})
    return {"repo": repo, "head": git(repo, "rev-parse", "HEAD").strip(), "commits": len(commits),
            "commits_with_py_mod": scanned, "events": events}


def main(repos):
    t0 = time.time()
    per = [run_repo(r) for r in repos]
    events = [e for r in per for e in r["events"]]
    for i, e in enumerate(events):
        rng = random.Random(SEED + i)
        ctl = rng.sample(e["pool"], min(len(e["clients"]), len(e["pool"])))
        changed = set(e.pop("changed"))
        e.pop("pool")
        e["control"] = ctl
        e["co_control"] = [x for x in ctl if x in changed]
    pairs = sum(len(e["clients"]) for e in events)
    co = sum(len(e["co_clients"]) for e in events)
    rho, lo, hi = wilson(co, pairs)
    rng = random.Random(SEED)
    boots = []
    for _ in range(BOOT):
        s = [events[rng.randrange(len(events))] for _ in events] if events else []
        n = sum(len(e["clients"]) for e in s)
        boots.append(sum(len(e["co_clients"]) for e in s) / n if n else 0.0)
    boots.sort()
    blo, bhi = (boots[int(0.025 * BOOT)], boots[int(0.975 * BOOT) - 1]) if events else (None, None)
    cpairs = sum(len(e["control"]) for e in events)
    cco = sum(len(e["co_control"]) for e in events)
    tpairs = sum(len(e["tests"]) for e in events)
    tco = sum(len(e["co_tests"]) for e in events)
    ks = sorted(len(e["clients"]) for e in events)
    kmed = ks[len(ks) // 2] if ks else None
    if len(events) < 30:
        verdict = "INCONCLUSIVE"
    elif lo >= 0.5 and blo >= 0.5:
        verdict = "PASS"
    elif hi < 0.5 and bhi < 0.5:
        verdict = "FALSIFIED"
    else:
        verdict = "INCONCLUSIVE"
    summary = {
        "verdict_H1_rho_ge_0_5": verdict, "events": len(events), "pairs": pairs, "co_modified_pairs": co,
        "rho": rho, "wilson95": [lo, hi], "bootstrap95_event_cluster": [blo, bhi],
        "events_with_any_co_client": sum(1 for e in events if e["co_clients"]),
        "mean_event_fraction": (sum(len(e["co_clients"]) / len(e["clients"]) for e in events) / len(events))
        if events else None,
        "control_pairs": cpairs, "control_co": cco, "control_rate": wilson(cco, cpairs)[0],
        "control_wilson95": list(wilson(cco, cpairs)[1:]),
        "test_pairs": tpairs, "test_co": tco, "test_rate": wilson(tco, tpairs)[0],
        "median_clients_k": kmed,
        "r_star_closure_model": 1 / (kmed + 1) if kmed else None,
        "r_star_edit": 1 / (1 + rho * kmed) if kmed and rho is not None else None,
        "per_repo": [{"repo": r["repo"].rstrip("/").split("/")[-1], "head": r["head"], "commits": r["commits"],
                      "commits_with_py_mod": r["commits_with_py_mod"], "events": len(r["events"]),
                      "pairs": sum(len(e["clients"]) for e in r["events"]),
                      "co": sum(len(e["co_clients"]) for e in r["events"])} for r in per],
        "seconds": round(time.time() - t0, 2), "python": sys.version.split()[0], "seed": SEED,
        "window": WINDOW, "bootstrap": BOOT,
    }
    for r in per:
        r["repo"] = r["repo"].rstrip("/").split("/")[-1]
    json.dump({"summary": summary, "repos": per}, sys.stdout, indent=1)
    print()


if __name__ == "__main__":
    main(sys.argv[1:])
