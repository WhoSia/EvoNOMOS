"""Use built-in inputs to distinguish semantic agreement from dispatch coherence."""
from collections.abc import Collection, Iterable, Sized
from functools import singledispatch
from itertools import permutations
import json
import sys


def run():
    values = [[], {}, (), set(), range(0), '', 0, iter(())]
    labels = [type(x).__name__ for x in values]
    rows = []
    for order in permutations((Sized, Iterable)):
        @singledispatch
        def f(x): return 'base'
        def agreed(x): return 'shared'
        for abc in order:
            f.register(abc, agreed)
        assert f.registry[Sized] is f.registry[Iterable]
        def observe():
            result = []
            for x in values:
                try:
                    result.append(f(x))
                except RuntimeError as e:
                    assert str(e).startswith('Ambiguous dispatch:')
                    result.append('ambiguous')
            return result
        before = observe()
        assert before == ['ambiguous'] * 6 + ['base', 'shared']
        # Collection is a more specific ABC covering these six intersections.
        f.register(Collection, agreed)
        after = observe()
        assert after == ['shared'] * 6 + ['base', 'shared']
        rows.append(dict(order=[a.__name__ for a in order], before=before, after=after))
    return dict(python=sys.version, input_types=labels, trials=rows)


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
