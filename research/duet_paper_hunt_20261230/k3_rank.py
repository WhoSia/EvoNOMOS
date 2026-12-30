"""K3: rank agreement of static closure size and runtime set size on K2 rows.

Usage: python3 -I k3_rank.py k2_result.json > k3_result.json   (protocol: PROTOCOL_K3.md)
"""
import json
import random
import sys

SEED, BOOT = 20261230, 5000


def ranks(xs):
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    r = [0.0] * len(xs)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        for t in range(i, j + 1):
            r[order[t]] = (i + j) / 2 + 1
        i = j + 1
    return r


def pearson(a, b):
    n = len(a)
    ma, mb = sum(a) / n, sum(b) / n
    cov = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    va = sum((x - ma) ** 2 for x in a)
    vb = sum((y - mb) ** 2 for y in b)
    return cov / (va * vb) ** 0.5 if va and vb else 0.0


def spearman(a, b):
    return pearson(ranks(a), ranks(b))


def kendall_b(a, b):
    c = d = ta = tb = 0
    for i in range(len(a)):
        for j in range(i + 1, len(a)):
            x, y = a[i] - a[j], b[i] - b[j]
            if x == 0 and y == 0:
                continue
            if x == 0:
                ta += 1
            elif y == 0:
                tb += 1
            elif x * y > 0:
                c += 1
            else:
                d += 1
    return (c - d) / (((c + d + ta) * (c + d + tb)) ** 0.5)


def main(path):
    rows = json.load(open(path))["rows"]
    s = [r["static"] for r in rows]
    t = [r["runtime"] for r in rows]
    rho = spearman(s, t)
    rng = random.Random(SEED)
    boots = []
    for _ in range(BOOT):
        idx = [rng.randrange(len(rows)) for _ in rows]
        boots.append(spearman([s[i] for i in idx], [t[i] for i in idx]))
    boots.sort()
    lo, hi = boots[int(0.025 * BOOT)], boots[int(0.975 * BOOT) - 1]
    verdict = "PASS" if lo >= 0.8 else "FALSIFIED" if hi < 0.8 else "INCONCLUSIVE"
    top_t = {r["module"] for r in sorted(rows, key=lambda r: -r["runtime"])[:15]}
    top_s = {r["module"] for r in sorted(rows, key=lambda r: -r["static"])[:15]}
    json.dump({"verdict_H3": verdict, "n": len(rows), "spearman": rho, "bootstrap95": [lo, hi],
               "kendall_tau_b": kendall_b(s, t), "top15_overlap": len(top_t & top_s) / 15,
               "top15_runtime": sorted(top_t), "top15_static": sorted(top_s), "seed": SEED,
               "bootstrap": BOOT}, sys.stdout, indent=1)
    print()


if __name__ == "__main__":
    main(sys.argv[1])
