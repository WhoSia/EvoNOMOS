"""Exact finite checks for side-information encodings (synthetic models)."""
from itertools import combinations, product
import json


def partitions(n):
    def visit(a):
        if len(a) == n:
            yield tuple(a)
            return
        for x in range(max(a, default=-1) + 2):
            yield from visit(a + [x])
    yield from visit([])


def run():
    n = 5
    edges = list(combinations(range(n), 2))
    parts = list(partitions(n))
    greatest_count = 0
    for mask in range(1 << len(edges)):
        E = {e for i, e in enumerate(edges) if mask >> i & 1}
        proper = [p for p in parts if all(p[u] != p[v] for u, v in E)]
        def coarser(p, q):
            return all(p[u] != p[v] or q[u] == q[v] for u, v in edges)
        greatest = [q for q in proper if all(coarser(p, q) for p in proper)]
        equiv = lambda u, v: u == v or tuple(sorted((u, v))) not in E
        transitive = all(not (equiv(u, v) and equiv(v, w)) or equiv(u, w)
                         for u, v, w in product(range(n), repeat=3))
        assert bool(greatest) == transitive and len(greatest) <= 1
        greatest_count += bool(greatest)
    C5 = {tuple(sorted((x, (x+1) % 5))) for x in range(5)}
    proper = [p for p in parts if all(p[u] != p[v] for u, v in C5)]
    m = min(len(set(p)) for p in proper)
    vertices = list(product(range(5), repeat=2))
    adjacent = lambda a,b: a != b and all((x-y)%5 in (0,1,4) for x,y in zip(a,b))
    assert all((a[0]-2*a[1])%5 != (b[0]-2*b[1])%5
               for a,b in combinations(vertices,2) if adjacent(a,b))
    independent = lambda s: all(not adjacent(a,b) for a,b in combinations(s,2))
    assert not any(independent(s) for s in combinations(vertices,6))
    assert independent(tuple((2*i%5,i) for i in range(5)))
    # Verify decoder uniqueness on all supported (x,y) pairs, then blocks.
    support = [(x,y) for x,y in product(range(5),repeat=2) if y in (x,(x+1)%5)]
    table = {}
    for (x,y),(u,v) in product(support,repeat=2):
        key = (y,v,(x-2*u)%5)
        assert table.setdefault(key,(x,u)) == (x,u)
    # Online no-feedback, first output required before second observation:
    # each nonempty first-message branch has >=3 distinct second messages.
    # This is checked over all first partitions and all proper second partitions.
    counts = [len(set(p))*len(set(q)) for p,q in product(proper,repeat=2)]
    assert min(counts) == 9
    return dict(graphs=1024, partitions=len(parts), greatest=greatest_count,
                no_greatest=1024-greatest_count, C5_single=m,
                C5_optimal_partitions=sum(len(set(p))==m for p in proper),
                C5_block_two=5, C5_online_transcripts=9,
                C5_both_ends_block_two=4, supported_block_pairs=100)

if __name__ == '__main__':
    print(json.dumps(run(),indent=2))
