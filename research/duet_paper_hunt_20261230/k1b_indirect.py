"""K1b: co-modification of indirect importers. Protocol: PROTOCOL_K1B.md.

Usage: python3 -I k1b_indirect.py REPOS_DIR > k1b_result.json
"""
import json
import os
import random
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import k1_comodify as k1  # noqa: E402


def closure(importers, f):
    seen, stack = set(), [f]
    while stack:
        for x in importers.get(stack.pop(), ()):
            if x not in seen:
                seen.add(x)
                stack.append(x)
    seen.discard(f)
    return seen


def boot(rows, key):
    rng = random.Random(k1.SEED)
    out = []
    for _ in range(k1.BOOT):
        sample = rng.choices(rows, k=len(rows))
        n = sum(r[key][1] for r in sample)
        if n:
            out.append(sum(r[key][0] for r in sample) / n)
    out.sort()
    return [out[int(0.025 * len(out))], out[int(0.975 * len(out))]]


def main(root):
    prior = json.load(open(os.path.join(HERE, "k1_result.json")))
    rows, index, short_control = [], 0, 0
    for repo in prior["repos"]:
        path = os.path.join(root, repo["repo"])
        head = k1.git(path, "rev-parse", "HEAD").strip()
        assert head == repo["head"], (repo["repo"], head)
        blobs = k1.Blobs(path)
        for ev in repo["events"]:
            p = k1.git(path, "rev-list", "--parents", "-n", "1", ev["commit"]).split()[1]
            info, importers, _ = k1.snapshot(path, blobs, p)
            f = ev["module"]
            changed = {x.split("\t", 1)[1] for x in
                       k1.git(path, "diff", "--name-status", "--no-renames", p, ev["commit"]).splitlines()}
            direct = {x for x in importers.get(f, ()) if not k1.is_test(x)}
            assert sorted(direct) == ev["clients"], (ev["commit"], f)
            assert sorted(direct & changed) == ev["co_clients"], (ev["commit"], f)
            every = {x for x in closure(importers, f) if not k1.is_test(x)}
            indirect = every - direct
            outside = sorted(x for x in info if x != f and not k1.is_test(x) and x not in closure(importers, f))
            row = {"repo": repo["repo"], "commit": ev["commit"], "module": f}
            for key, group in (("direct", direct), ("indirect", indirect), ("closure", every)):
                row[key] = [len(group & changed), len(group)]
            if len(outside) >= len(indirect):
                pick = random.Random(k1.SEED + index).sample(outside, len(indirect))
                row["control"] = [len(set(pick) & changed), len(pick)]
            else:
                short_control += 1
                row["control"] = [0, 0]
            rows.append(row)
            index += 1
    groups = {}
    for name, subset in [("all", rows)] + [(r, [x for x in rows if x["repo"] == r])
                                           for r in sorted({x["repo"] for x in rows})]:
        g = {"events": len(subset)}
        for key in ("direct", "indirect", "closure", "control"):
            k = sum(x[key][0] for x in subset)
            n = sum(x[key][1] for x in subset)
            g[key] = {"co": k, "pairs": n, "rate": k / n if n else None,
                      "bootstrap95": boot(subset, key) if n else None}
        g["median_direct"] = statistics.median(x["direct"][1] for x in subset)
        g["median_closure"] = statistics.median(x["closure"][1] for x in subset)
        groups[name] = g
    a = groups["all"]
    if a["indirect"]["rate"] >= a["direct"]["rate"]:
        verdict = "ASSUMPTION_REFUTED"
    elif a["indirect"]["bootstrap95"][1] < a["direct"]["bootstrap95"][0]:
        verdict = "ASSUMPTION_SUPPORTED"
    else:
        verdict = "UNDECIDED"
    json.dump({"verdict": verdict, "events_without_control": short_control, "groups": groups, "rows": rows},
              sys.stdout, indent=1)
    print()


if __name__ == "__main__":
    main(sys.argv[1])
