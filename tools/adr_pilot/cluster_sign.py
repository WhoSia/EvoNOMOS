"""S3 secondary sign diagnostic. No real evaluation or gate activation here.
Read sealed JSON probabilities with json.loads(..., parse_float=Decimal).
"""
from collections import defaultdict
from decimal import Decimal
from fractions import Fraction
from math import comb


def probability(value):
    if type(value) not in (int, Decimal, str):
        raise ValueError('original finite decimal required; binary floats forbidden')
    d = Decimal(value)
    if not d.is_finite() or not 0 <= d <= 1:
        raise ValueError('invalid probability')
    return Fraction(d)


def tail(wins, losses):
    if type(wins) is not int or type(losses) is not int or min(wins, losses) < 0:
        raise ValueError('invalid counts')
    n = wins + losses
    return None if n == 0 else Fraction(sum(comb(n, j) for j in range(wins, n + 1)), 2**n)


def diagnostic(manifest, labels, predictions, models, *, assumptions_justified=False):
    """Equal organization weights, fully observed clusters only; never change primary Brier target."""
    if len(models) < 2 or len(set(models)) != len(models) or any(not isinstance(m, str) or not m for m in models):
        raise ValueError('invalid frozen reader IDs')
    ids, groups = {}, defaultdict(list)
    for row in manifest:
        i, c = row['id'], row['cluster']
        if not isinstance(i, str) or not i or not isinstance(c, str) or not c or i in ids:
            raise ValueError('invalid or duplicate frozen decision')
        ids[i] = c
        groups[c].append(i)
    if not ids:
        raise ValueError('empty manifest')
    labs = {}
    for row in labels:
        i = row['id']
        if i not in ids or i in labs or row['label'] not in ('positive', 'negative', 'unknown'):
            raise ValueError('invalid label record')
        labs[i] = row['label']
    pred, invalid = {}, set()
    for row in predictions:
        i, m, a = row['id'], row['model'], row['arm']
        if i not in ids or m not in models or a not in ('A1', 'A2'):
            raise ValueError('out-of-frame prediction')
        k = (i, m, a)
        if k in pred:
            invalid.add(ids[i])
        try:
            pred[k] = probability(row['p'])
        except (ValueError, ArithmeticError, TypeError):
            invalid.add(ids[i])
            pred[k] = None
    wins = losses = ties = 0
    excluded, signs = {}, {}
    for c, members in sorted(groups.items()):
        reasons = []
        if any(labs.get(i, 'unknown') == 'unknown' for i in members):
            reasons.append('unknown_or_missing_label')
        if c in invalid or any(pred.get((i, m, a)) is None for i in members for m in models for a in ('A1', 'A2')):
            reasons.append('invalid_or_missing_pair')
        if reasons:
            excluded[c] = reasons
            continue
        d = sum(((pred[i, m, 'A2'] - int(labs[i] == 'positive'))**2 -
                 (pred[i, m, 'A1'] - int(labs[i] == 'positive'))**2)
                for i in members for m in models) / (len(members) * len(models))
        signs[c] = str(d)
        wins += d < 0
        losses += d > 0
        ties += d == 0
    p = tail(wins, losses) if assumptions_justified is True else None
    return {'scope': 'conditional fully observed non-tied organization signs; secondary only; S3 HOLD',
            'organizations': len(groups), 'wins': wins, 'losses': losses, 'ties': ties,
            'excluded': excluded, 'cluster_deltas_A2_minus_A1': signs,
            'p_exact': str(p) if p is not None else None,
            'p_withheld_reason': None if p is not None else ('no nonties' if assumptions_justified is True else 'independence/sign-null not externally justified')}


def selftest():
    from itertools import product
    checked = 0
    for n in range(1, 11):
        words = list(product((0, 1), repeat=n))
        for w in range(n + 1):
            assert tail(w, n-w) == Fraction(sum(sum(x) >= w for x in words), len(words))
            checked += 1
    assert tail(0, 0) is None
    models = ['r1', 'r2']
    manifest = [{'id': i, 'cluster': i} for i in ['win', 'loss', 'tie', 'unknown', 'invalid']]
    labels = [{'id': i['id'], 'label': 'unknown' if i['id']=='unknown' else 'negative'} for i in manifest]
    pairs = {'win': ('0.5', '0.1'), 'loss': ('0.1', '0.5'), 'tie': ('0.10', '0.100'), 'unknown': ('0.2','0.3'), 'invalid': ('0.1','0.2')}
    predictions = [{'id': i, 'model': m, 'arm': a, 'p': p} for i, ps in pairs.items() for m in models for a,p in zip(('A1','A2'),ps)]
    predictions = [r for r in predictions if (r['id'],r['model'],r['arm']) != ('invalid','r1','A2')]
    out = diagnostic(manifest, labels, predictions, models, assumptions_justified=True)
    assert (out['wins'],out['losses'],out['ties'],out['p_exact']) == (1,1,1,'3/4')
    assert set(out['excluded']) == {'unknown','invalid'}
    assert diagnostic(manifest, labels, predictions, models)['p_exact'] is None
    assert Fraction(9,10)*Fraction(-1,10)+Fraction(1,10)*Fraction(9,10)==0
    try:
        probability(.1)
    except ValueError:
        pass
    else:
        raise AssertionError('binary float accepted')
    return {'exact_tail_checks':checked,'fixture':out,'real_evaluation':False,'mean_estimand_counterexample':True}


if __name__ == '__main__':
    import json
    print(json.dumps(selftest(), indent=2))
