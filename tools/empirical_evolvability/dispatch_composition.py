"""PEP 443 composition fixture: disjoint registration keys need not compose.
Run with python dispatch_composition.py; synthetic clients, actual functools.
"""
from abc import ABC
from functools import singledispatch
from itertools import permutations
import json
import sys


def trial(order, overlap, repair=False):
    class A(ABC): pass
    class B(ABC): pass
    class Left: pass
    class Right: pass
    class Both: pass
    A.register(Left)
    B.register(Right)
    A.register(Both)
    if overlap:
        B.register(Both)

    @singledispatch
    def classify(x): return 'base'

    def left(x): return 'A'
    def right(x): return 'B'
    def joined(x): return 'AB'
    for name in order:
        cls, fn = {'A': (A, left), 'B': (B, right)}[name]
        classify.register(cls, fn)
    if repair:
        classify.register(Both, joined)
    result = []
    for cls in (Left, Right, Both):
        try:
            result.append(classify(cls()))
        except RuntimeError as exc:
            assert str(exc).startswith('Ambiguous dispatch:')
            result.append('ambiguous')
    return result


def run():
    rows = []
    for overlap in (False, True):
        for order in [(), ('A',), ('B',), *permutations(('A', 'B'))]:
            got = trial(order, overlap)
            expected = ['A' if 'A' in order else 'base',
                        'B' if 'B' in order else 'base',
                        'ambiguous' if overlap and len(order) == 2 else
                        'A' if 'A' in order else
                        'B' if overlap and 'B' in order else 'base']
            assert got == expected, (order, overlap, got, expected)
            rows.append(dict(overlap=overlap, order=order, outputs=got))
    for order in permutations(('A', 'B')):
        assert trial(order, True, repair=True) == ['A', 'B', 'AB']
    return dict(python=sys.version, trials=rows, joint_repair_orders=2)


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
