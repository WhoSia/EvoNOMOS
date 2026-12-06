"""Explicit C5 block codes and colorings; theta certificate from Lovasz 1979."""
from itertools import product, combinations
from math import cos, pi, sqrt, isclose
import json


def run():
    def adjacent(a, b):
        return a != b and all((x-y)%5 in (0, 1, 4) for x, y in zip(a, b))
    t = cos(pi/5)
    assert isclose(5*t/(1+t), sqrt(5))
    rows = []
    for m in (1, 2):
        words = list(product(range(5), repeat=2*m))
        def color(w):
            return tuple((w[i]-2*w[i+1])%5 for i in range(0, len(w), 2))
        groups = {}
        for w in words:
            groups.setdefault(color(w), []).append(w)
        assert len(groups) == 5**m
        assert all(len(g) == 5**m for g in groups.values())
        assert all(not adjacent(a,b) for g in groups.values() for a,b in combinations(g,2))
        # Analytic upper alpha <= theta(C5)^(2m) = 5^m.
        # Thus chi >= |V|/alpha >= 5^m; explicit coloring attains it.
        rows.append(dict(block=2*m, vertices=len(words), colors=len(groups),
                         independent_witness=len(next(iter(groups.values()))),
                         within_color_pairs=sum(len(g)*(len(g)-1)//2 for g in groups.values()),
                         independent_coordinate_colors=3**(2*m)))
    return rows


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
