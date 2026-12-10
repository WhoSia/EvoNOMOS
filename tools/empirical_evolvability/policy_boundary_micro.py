"""Retrospective pathlib policy-boundary comparison; finite authored edit grammar."""
import hashlib
import inspect
import itertools
import json
import pathlib
import posixpath
import re
import sys

P = pathlib.PurePosixPath
NAMES = [''.join(s) for n in range(1, 6) for s in itertools.product('ab.', repeat=n)]
NAMES += ['/', 'dir/library.', 'dir/foo.tar.', 'dir/.profile', 'dir/.profile.txt']
ARGS = ('.txt', '', '.')
DEMANDS = {'common': (1,1,1,1), 'suffix_only': (1,0,0,0), 'stem_only': (0,1,0,0)}


def split(name, new=False):
    if new:
        return posixpath.splitext(name)
    i = name.rfind('.')
    return (name[:i], name[i:]) if 0 < i < len(name)-1 else (name, '')


def oracle_new_split(name):
    m = re.search(r'\.[^.]*$', name.lstrip('.'))
    return (name[:-len(m.group())], m.group()) if m else (name, '')


def observe(p):
    def change(s):
        try:
            return ['ok', str(p.with_suffix(s))]
        except ValueError:
            return ['ValueError']
    return [p.suffix, p.stem, p.suffixes, *[change(s) for s in ARGS]]


def expected(path, policies):
    a,b,c,d = policies
    p = P(path)
    ns, nx = oracle_new_split(p.name)
    stem = ns if b else p.stem
    suffixes = re.findall(r'\.[^.]*', p.name.lstrip('.')) if c else p.suffixes
    changes = []
    for s in ARGS:
        if not stem or (s == '.' and not d):
            changes.append(['ValueError'])
        else:
            try:
                changes.append(['ok', str(p.with_name(stem+s))])
            except ValueError:
                changes.append(['ValueError'])
    return [nx if a else p.suffix, stem, suffixes, *changes]


def class_for(arm, config):
    if arm == 'independent':
        a,b,c,d = config
        class Candidate(P):
            @property
            def suffix(self):
                return posixpath.splitext(self.name)[1] if a else super().suffix
            @property
            def stem(self):
                return posixpath.splitext(self.name)[0] if b else super().stem
    else:
        default, a,b,c,d = config
        if arm == 'rigid':
            def shared(name):
                return split(name, default)
            class Candidate(P):
                @property
                def suffix(self):
                    return super().suffix if a == 0 else shared(self.name)[1]
                @property
                def stem(self):
                    return super().stem if b == 0 else shared(self.name)[0]
        else:
            def shared(name, policy=None):
                return split(name, default if policy is None else policy)
            class Candidate(P):
                @property
                def suffix(self):
                    return shared(self.name, a)[1]
                @property
                def stem(self):
                    return shared(self.name, b)[0]
    class Complete(Candidate):
        @property
        def suffixes(self):
            return ['.'+x for x in self.name.lstrip('.').split('.')[1:]] if c else super().suffixes
        def with_suffix(self, suffix):
            if not d:
                return super().with_suffix(suffix)
            stem = self.stem
            if not stem or (suffix and not suffix.startswith('.')):
                raise ValueError('invalid suffix or empty stem')
            return self.with_name(stem+suffix)
    return Complete


def configs(arm):
    if arm == 'independent':
        return list(itertools.product((0,1), repeat=4)), (0,0,0,0)
    opts = (None,0) if arm == 'rigid' else (None,0,1)
    return list(itertools.product((0,1),opts,opts,(0,1),(0,1))), (0,None,None,0,0)


def main():
    if sys.version_info[:2] != (3,13):
        raise RuntimeError('requires Python 3.13 baseline')
    old = [observe(P(n)) for n in NAMES]
    targets = {d: [expected(n,p) for n in NAMES] for d,p in DEMANDS.items()}
    assert old == [expected(n,(0,0,0,0)) for n in NAMES]
    rows = []
    results = {}
    for arm in ('independent','rigid','parameterized'):
        cs, base = configs(arm)
        normalization = 0 if arm == 'independent' else 3
        for config in cs:
            cls = class_for(arm,config)
            observations = [observe(cls(n)) for n in NAMES]
            cost = sum(x!=y for x,y in zip(config,base))
            row = dict(arm=arm,config=config,cost=cost,baseline_matches=sum(x==y for x,y in zip(observations,old)),matches={})
            for demand, target in targets.items():
                bad = [i for i,(x,y) in enumerate(zip(observations,target)) if x!=y]
                row['matches'][demand] = dict(n=len(NAMES)-len(bad),first_mismatch=None if not bad else dict(name=NAMES[bad[0]],actual=observations[bad[0]],expected=target[bad[0]]))
            rows.append(row)
            if config==base:
                assert observations==old
        results[arm] = {}
        for demand in DEMANDS:
            good = [r for r in rows if r['arm']==arm and r['matches'][demand]['n']==len(NAMES)]
            minimum=min(r['cost'] for r in good)
            results[arm][demand]=dict(minimum=minimum,with_normalization=minimum+normalization,solutions=[r['config'] for r in good if r['cost']==minimum],eligible=len(good))
    expected_costs={'independent':[4,1,1],'rigid':[3,2,2],'parameterized':[3,1,1]}
    mismatches=[(a,d,results[a][d]['minimum'],v) for a,vs in expected_costs.items() for d,v in zip(DEMANDS,vs) if results[a][d]['minimum']!=v]
    source=inspect.getsourcefile(P)
    with open(source,'rb') as f: source_hash=hashlib.sha256(f.read()).hexdigest()
    print(json.dumps(dict(python=sys.version,stdlib_path=source,stdlib_sha256=source_hash,names=NAMES,n=len(NAMES),configurations=len(rows),observations=len(rows)*len(NAMES),results=results,rows=rows,mismatches=mismatches),indent=2,sort_keys=True))
    assert not mismatches, mismatches

if __name__=='__main__':
    main()
