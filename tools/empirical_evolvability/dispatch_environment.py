"""A fixed generic registry can change behavior after external ABC edits."""
from abc import ABC, get_cache_token
from functools import singledispatch
import json
import sys


def run():
    class A(ABC): pass
    class B(ABC): pass
    class C: pass
    class Control: pass

    @singledispatch
    def f(x): return 'base'

    f.register(A, lambda x: 'A')
    f.register(B, lambda x: 'B')
    before_registry = dict(f.registry)
    before_mro = C.__mro__
    rows = []

    def observe(stage, expected):
        try:
            actual = f(C())
        except RuntimeError as exc:
            assert str(exc).startswith('Ambiguous dispatch:')
            actual = 'ambiguous'
        assert actual == expected
        assert f(Control()) == 'base'
        assert dict(f.registry) == before_registry
        assert C.__mro__ == before_mro
        rows.append(dict(stage=stage, output=actual,
                         membership=[issubclass(C, A), issubclass(C, B)],
                         token=get_cache_token()))

    observe('warm base cache', 'base')
    observe('repeat', 'base')
    token = get_cache_token()
    A.register(C)
    assert get_cache_token() != token
    observe('external A membership', 'A')
    observe('warm A cache', 'A')
    token = get_cache_token()
    B.register(C)
    assert get_cache_token() != token
    observe('external B membership', 'ambiguous')
    observe('repeat ambiguity', 'ambiguous')
    return dict(python=sys.version, registry_unchanged=True,
                nominal_mro_unchanged=True, observations=rows)


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
