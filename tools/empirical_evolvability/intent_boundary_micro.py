"""Source-equivalent 3.14 lexical methods over native 3.13 PurePosixPath."""
import json
import pathlib
import posixpath
import sys

PATHS = ('Mr. Smith resume for review', 'report. draft', 'archive.tar.gz',
         'library.', '.profile', 'file', 'a.b c', 'a.b c.d', 'a. b.c',
         'dir/Mr. Smith resume for review', 'dir/.png', 'dir/name with spaces.txt')
P = pathlib.PurePosixPath

class Lexical(P):
    @property
    def suffix(self):
        name = self.name.lstrip('.')
        i = name.rfind('.')
        return name[i:] if i != -1 else ''

    @property
    def suffixes(self):
        return ['.' + ext for ext in self.name.lstrip('.').split('.')[1:]]

    @property
    def stem(self):
        name = self.name
        i = name.rfind('.')
        if i != -1 and name[:i].lstrip('.'):
            return name[:i]
        return name

    def with_suffix(self, suffix):
        stem = self.stem
        if not stem or (suffix and not suffix.startswith('.')):
            raise ValueError('invalid name or suffix')
        return self.with_name(stem + suffix)

    def with_stem(self, stem):
        suffix = self.suffix
        if suffix and not stem:
            raise ValueError('empty stem')
        return self.with_name(stem + suffix)

class Heuristic(Lexical):
    @property
    def suffix(self):
        s = super().suffix
        return '' if any(c.isspace() for c in s) else s

    @property
    def stem(self):
        s = self.suffix
        return self.name[:-len(s)] if s else self.name

    @property
    def suffixes(self):
        return [s for s in super().suffixes if not any(c.isspace() for c in s)]

class Explicit(Lexical):
    def append_suffix(self, suffix):
        return self.with_name(self.name + suffix)


def observe(p):
    return [p.suffix, p.stem, p.suffixes, str(p.with_suffix('.pdf')), str(p.with_stem('renamed'))]


def reference(path):
    p = P(path)
    stem, suffix = posixpath.splitext(p.name)
    return [suffix, stem, ['.'+s for s in p.name.lstrip('.').split('.')[1:]],
            str(p.with_name(stem+'.pdf')), str(p.with_name('renamed'+suffix))]


def main():
    assert sys.version_info[:2] == (3,13)
    rows = []
    failures = []
    for path in PATHS:
        old = observe(P(path))
        base = reference(path)
        assert observe(Lexical(path)) == base, path
        desired = str(P(path).with_name(P(path).name+'.pdf'))
        for arm, cls in [('baseline', Lexical), ('heuristic', Heuristic), ('explicit', Explicit)]:
            p = cls(path)
            obs = observe(p)
            appended = str(p.append_suffix('.pdf') if arm=='explicit' else p.with_suffix('.pdf'))
            rows.append(dict(path=path, arm=arm, native_old=old, reference=base, observed=obs,
                             expected_append=desired, append_result=appended,
                             protected=obs==base, append_ok=appended==desired,
                             changed_observers=[i for i,(a,b) in enumerate(zip(obs,base)) if a!=b]))
    counts = {a:{k:sum(r[k] for r in rows if r['arm']==a) for k in ('protected','append_ok')} for a in ('baseline','heuristic','explicit')}
    for r in rows:
        if r['arm']=='baseline' and not r['protected']: failures.append('baseline protection')
        if r['arm']=='explicit' and not (r['protected'] and r['append_ok']): failures.append('explicit contract')
        if 'Mr. Smith' in r['path'] and r['arm']=='heuristic' and not (r['append_ok'] and not r['protected']): failures.append('report witness')
    collision = next(r for r in rows if r['arm']=='baseline' and r['path']==PATHS[0])
    assert collision['reference'][3]!=collision['expected_append']
    assert P('library.').suffix=='' and Lexical('library.').suffix=='.'
    assert Lexical('.profile').suffix=='' and Lexical('.png').suffix==''
    assert counts['heuristic']['append_ok']<len(PATHS)
    result = dict(python=sys.version, rows=rows, counts=counts,
                  collision={'same_input':PATHS[0], 'suffix_argument':'.pdf', 'replace':collision['reference'][3], 'append':collision['expected_append']},
                  explicit_new_operation_calls=len(PATHS), failures=failures)
    print(json.dumps(result,indent=2,sort_keys=True))
    assert not failures

if __name__=='__main__': main()
