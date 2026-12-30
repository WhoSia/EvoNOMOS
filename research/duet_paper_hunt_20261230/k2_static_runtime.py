"""K2 kill-gate: static AST import closure vs runtime-loaded modules (CPython stdlib).

Usage: python3 -I -S k2_static_runtime.py > k2_result.json
Protocol: PROTOCOL_K2.md (sealed before the first run). Standard library only.
"""
import ast
import collections
import hashlib
import json
import math
import os
import subprocess
import sys
import sysconfig
import time

EXCLUDE = {"antigravity", "this", "idlelib", "turtledemo", "tkinter", "turtle", "test", "ensurepip",
           "lib2to3", "pydoc_data"}
STD = sysconfig.get_paths()["stdlib"]
PROBE = ("import sys\nb=set(sys.modules)\nimport {m}\n"
         "new=sorted(set(sys.modules)-b)\nprint(repr(new))")


def file_of(name):
    base = os.path.join(STD, *name.split("."))
    if os.path.isfile(base + ".py"):
        return base + ".py", False
    if os.path.isfile(os.path.join(base, "__init__.py")):
        return os.path.join(base, "__init__.py"), True
    return None, False


def parents(name):
    parts = name.split(".")
    return [".".join(parts[: i + 1]) for i in range(len(parts))]


_cache = {}


def direct(name):
    if name in _cache:
        return _cache[name]
    path, is_pkg = file_of(name)
    out = set()
    if path:
        try:
            tree = ast.parse(open(path, "rb").read())
        except (SyntaxError, ValueError):
            tree = None
        base_parts = name.split(".") if is_pkg else name.split(".")[:-1]
        for node in ast.walk(tree) if tree else []:
            if isinstance(node, ast.Import):
                for a in node.names:
                    out.update(parents(a.name))
            elif isinstance(node, ast.ImportFrom):
                if node.level:
                    bp = base_parts[: len(base_parts) - (node.level - 1)] if node.level - 1 <= len(base_parts) else []
                    mod = ".".join([*bp, node.module] if node.module else bp)
                else:
                    mod = node.module or ""
                if not mod:
                    continue
                out.update(parents(mod))
                for a in node.names:
                    sub = mod + "." + a.name
                    if file_of(sub)[0]:
                        out.add(sub)
    out.discard(name)
    _cache[name] = out
    return out


def closure(name):
    seen, stack = set(), [name]
    while stack:
        n = stack.pop()
        for d in direct(n):
            if d not in seen:
                seen.add(d)
                stack.append(d)
    seen.discard(name)
    return seen


def wilson(k, n, z=1.96):
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return p, c - h, c + h


def main():
    t0 = time.time()
    names = sorted(n for n in sys.stdlib_module_names
                   if not n.startswith("_") and n not in EXCLUDE and file_of(n)[0])
    h = hashlib.sha256()
    for root, dirs, files in sorted(os.walk(STD)):
        dirs.sort()
        for f in sorted(files):
            if f.endswith(".py"):
                p = os.path.join(root, f)
                h.update(p[len(STD):].encode() + hashlib.sha256(open(p, "rb").read()).digest())
    rows, failed = [], []
    for m in names:
        try:
            r = subprocess.run([sys.executable, "-I", "-S", "-c", PROBE.format(m=m)], capture_output=True,
                               text=True, timeout=20, stdin=subprocess.DEVNULL)
        except subprocess.TimeoutExpired:
            failed.append({"module": m, "error": "timeout"})
            continue
        if r.returncode != 0:
            failed.append({"module": m, "error": (r.stderr.strip().splitlines() or ["?"])[-1][:200]})
            continue
        runtime = set(ast.literal_eval(r.stdout.strip().splitlines()[-1])) - {m}
        static = closure(m)
        only = sorted(runtime - static)
        rows.append({"module": m, "static": len(static), "runtime": len(runtime), "runtime_only": only,
                     "static_only": len(static - runtime)})
    n = len(rows)
    k = sum(1 for r in rows if r["runtime_only"])
    p, lo, hi = wilson(k, n) if n else (None, None, None)
    verdict = ("INCONCLUSIVE" if n < 60 else "PASS" if lo >= 0.10 else "FALSIFIED" if hi < 0.10
               else "INCONCLUSIVE")
    ratios = sorted(r["static"] / max(1, r["runtime"]) for r in rows)
    freq = collections.Counter(x for r in rows for x in r["runtime_only"])
    summary = {"verdict_H2": verdict, "modules": n, "failed": len(failed), "with_runtime_only": k,
               "share": p, "wilson95": [lo, hi],
               "median_overapprox_ratio": ratios[n // 2] if n else None,
               "mean_runtime_only": sum(len(r["runtime_only"]) for r in rows) / n if n else None,
               "top_runtime_only": freq.most_common(15), "python": sys.version, "stdlib": STD,
               "stdlib_py_tree_sha256": h.hexdigest(), "seconds": round(time.time() - t0, 2)}
    json.dump({"summary": summary, "rows": rows, "failed": failed}, sys.stdout, indent=1)
    print()


if __name__ == "__main__":
    main()
