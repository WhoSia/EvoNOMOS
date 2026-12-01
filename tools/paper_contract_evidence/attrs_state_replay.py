"""Benign generated attrs state methods: positional vs named vs supplied old order.
No pickle deserialization; installed current library, not historical checkout.
"""
import hashlib
import importlib.metadata
import inspect
import itertools
import json
import sys
from pathlib import Path
import attr


def run():
    assert importlib.metadata.version('attrs') == '26.1.0'
    schemas = list(itertools.permutations('abc'))
    destinations = [s for k in range(1, 5) for s in itertools.permutations('abcd', k)]
    classes = {s: attr.make_class('State', list(s), slots=True) for s in destinations}
    assert len(destinations) == 64
    values = (11, 22, 33)
    rows = []
    for old in schemas:
        original = classes[old](*values)
        named = original.__getstate__()
        assert named == dict(zip(old, values))
        legacy = tuple(getattr(original, k) for k in old)
        for new in destinations:
            cls = classes[new]
            expected = {k: named[k] for k in new if k in named}
            row = {'old': ''.join(old), 'new': ''.join(new), 'expected': expected, 'arms': {}}
            for arm, state in [('tuple', legacy), ('named', named), ('tuple_old_order', dict(zip(old, legacy)))]:
                target = cls.__new__(cls)
                target.__setstate__(state)
                got = {k: getattr(target,k) for k in new if hasattr(target,k)}
                row['arms'][arm] = {'observed': got, 'equal': got == expected}
            rows.append(row)
    totals = {a:sum(r['arms'][a]['equal'] for r in rows) for a in rows[0]['arms']}
    strata = {}
    for label, predicate in [('same_order',lambda r:r['old']==r['new']),('same_names_reordered',lambda r:set(r['old'])==set(r['new']) and r['old']!=r['new']),('drop_only',lambda r:set(r['new'])<set(r['old'])),('add_only',lambda r:set(r['old'])<set(r['new'])),('add_and_drop',lambda r:'d' in r['new'] and not set(r['old'])<=set(r['new']))]:
        sub=[r for r in rows if predicate(r)]
        strata[label]={'n':len(sub),**{a:sum(r['arms'][a]['equal'] for r in sub) for a in totals}}
    assert sum(v['n'] for v in strata.values()) == len(rows)
    assert totals['named'] == totals['tuple_old_order'] == len(rows) == 384
    collision = [r for r in rows if r['new']=='abc']
    assert len({tuple(sorted(r['expected'].items())) for r in collision}) == 6
    assert sum(r['arms']['tuple']['equal'] for r in collision) == 1
    source=Path(inspect.getsourcefile(attr._make._ClassBuilder)).read_bytes()
    return {'python':sys.version,'attrs':importlib.metadata.version('attrs'),'installed_make_sha256':hashlib.sha256(source).hexdigest(),'pairs':len(rows),'executions':len(rows)*3,'totals':totals,'strata':strata,'collision':collision,'rows':rows}


if __name__=='__main__':
    result=run()
    Path(__file__).with_name('results.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k not in ('rows','collision')},indent=2))
