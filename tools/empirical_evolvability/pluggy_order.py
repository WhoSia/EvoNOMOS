"""Compare hook contracts using actual pluggy 1.6.0, synthetic plugins."""
from itertools import permutations, product
import json
import pluggy

spec = pluggy.HookspecMarker('evo')
impl = pluggy.HookimplMarker('evo')


class Spec:
    @spec(firstresult=True)
    def choose(self, x): pass

    @spec
    def collect(self, x): pass


class Plugin:
    def __init__(self, values):
        self.values = values

    @impl
    def choose(self, x): return self.values[x]

    @impl
    def collect(self, x): return self.values[x]


def run():
    assert pluggy.__version__ == '1.6.0'
    policies = list(product((None, 0, 1), repeat=2))
    counts = dict(pairs=0, first_equal=0, list_equal=0, bag_equal=0)
    for a, b in product(policies, repeat=2):
        results = []
        for order in permutations((a, b)):
            pm = pluggy.PluginManager('evo')
            pm.add_hookspecs(Spec)
            for i, p in enumerate(order):
                pm.register(Plugin(p), str(i))
            pm.check_pending()
            results.append(([pm.hook.choose(x=x) for x in range(2)],
                            [pm.hook.collect(x=x) for x in range(2)]))
        f = results[0][0] == results[1][0]
        l = results[0][1] == results[1][1]
        bag = list(map(sorted, results[0][1])) == list(map(sorted, results[1][1]))
        prediction = all(x is None or y is None or x == y for x,y in zip(a,b))
        assert f == l == prediction and bag
        counts['pairs'] += 1
        counts['first_equal'] += f
        counts['list_equal'] += l
        counts['bag_equal'] += bag
    return counts


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
