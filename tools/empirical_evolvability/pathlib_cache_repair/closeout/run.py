"""Pathlib cache-repair closeout — CPython 3.14.0 test_pathlib literal inputs and the complete-UNC boundary.

Run from this folder with python 3.14.0:
  python run.py PRE TESTDIR
PRE is the python/cpython v3.14.0 Lib/pathlib/__init__.py; TESTDIR holds the four v3.14.0 test_pathlib files
(test_pathlib.py, test_join.py, test_join_posix.py, test_join_windows.py). Prints the result JSON to stdout.
Standard library only.
"""
import ast, hashlib, itertools, json, ntpath, os, posixpath, sys, threading
from collections.abc import Sequence
from itertools import chain

BLOBS = {
    'pre': '12cf9f579cb32d3a1f0ac85924a028f8fadf2cdc',
    'test_pathlib.py': '177646724b0731f3ede2afa0b3c359b558605e3c',
    'test_join.py': 'f1a24204b4c30aab772683c5d00e6e99abd75cd3',
    'test_join_posix.py': 'd24fb1087c917c5db6ca4b1987100e93c45da89c',
    'test_join_windows.py': '2cc634f25efc6827828fbf9f752ca763e886f811',
}
W = ['', '.', 'a', 'a:b', 'C:', 'c:', 'C:a', 'C:/', 'D:', '/', '//', '//s', '//s/h',
     '//s/h/', '//?/', '//?/C:', '//?/UNC', '//?/UNC/s', '//./', '\\\\.\\x', ' ']
P = ['', '.', '..', '/', '//', '///', '//a', 'a', 'a/', 'a//b']

RAW_OLD = """        if len(paths) == 1:
            return paths[0]
        elif paths:
            # Join path segments from the initializer.
            path = self.parser.join(*paths)
            # Cache the joined path.
            paths.clear()
            paths.append(path)
            return path
        else:
            paths.append('')
            return ''
"""
RAW_REMOVAL = """        if len(paths) == 1:
            return paths[0]
        elif paths:
            # Join path segments from the initializer.
            return self.parser.join(*paths)
        else:
            return ''
"""
CACHE_OLD = """            path = self.parser.join(*paths)
            # Cache the joined path.
            paths.clear()
            paths.append(path)
            return path
"""
GUARDED = """            path = self.parser.join(*paths)
            # Cache the joined path only when the drive is not UNC-like.
            if not self.parser.splitroot(path)[0].startswith(('//', '\\\\')):
                paths.clear()
                paths.append(path)
            return path
"""
GUARDED_UNC = """            path = self.parser.join(*paths)
            # Cache only when the joined drive is not UNC-like, or is a complete ordinary UNC share.
            drive = self.parser.splitroot(path)[0].replace('/', '\\\\')
            share = drive[2:].split('\\\\') if drive.startswith('\\\\\\\\') else []
            unc_ok = (len(share) >= 2 and share[0] not in ('', '?', '.')
                      and share[1] not in ('', '.', '..'))
            if not self.parser.splitroot(path)[0].startswith(('//', '\\\\\\\\')) or unc_ok:
                paths.clear()
                paths.append(path)
            return path
"""


def read_checked(path, expected_blob):
    b = open(path, 'rb').read()
    got = hashlib.sha1(b'blob %d\0' % len(b) + b).hexdigest()
    assert got == expected_blob, (path, got, expected_blob)
    return b.decode(), hashlib.sha256(b).hexdigest()


def replace_once(s, a, b):
    assert s.count(a) == 1, a
    return s.replace(a, b)


def variant_sources(pre):
    yield 'original', pre
    yield 'removal', replace_once(pre, RAW_OLD, RAW_REMOVAL)
    yield 'guarded', replace_once(pre, CACHE_OLD, GUARDED)
    yield 'guarded_unc', replace_once(pre, CACHE_OLD, GUARDED_UNC)


def compile_variant(name, source):
    tree = ast.parse(source)
    classes = [n for n in tree.body if isinstance(n, ast.ClassDef)
               and n.name in ('_PathParents', 'PurePath', 'PurePosixPath', 'PureWindowsPath')]
    assert len(classes) == 4
    ns = dict(os=os, ntpath=ntpath, posixpath=posixpath, sys=sys, Sequence=Sequence,
              chain=chain, _raw_lock=threading.RLock(), __name__='pathlib_extract_' + name)
    exec(compile(ast.Module(body=classes, type_ignores=[]), ns['__name__'], 'exec'), ns)
    return ns


def is_str_const(n):
    return isinstance(n, ast.Constant) and isinstance(n.value, str)


def extract_test_literals(paths):
    ctor, suffixes = set(), set()
    for fp in paths:
        tree = ast.parse(open(fp, 'rb').read())
        for n in ast.walk(tree):
            if isinstance(n, ast.Call):
                fn = n.func
                if isinstance(fn, ast.Attribute):
                    name = fn.attr
                elif isinstance(fn, ast.Name):
                    name = fn.id
                else:
                    name = None
                if (name in ('cls', 'P', 'PureWindowsPath', 'PurePosixPath', 'PurePath', 'W')
                        and n.args and all(is_str_const(a) for a in n.args) and not n.keywords):
                    ctor.add(tuple(a.value for a in n.args))
                if name == 'joinpath' and n.args and all(is_str_const(a) for a in n.args):
                    suffixes.add(tuple(a.value for a in n.args))
            if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Div) and is_str_const(n.right):
                suffixes.add((n.right.value,))
    return sorted(ctor), sorted(suffixes)


def obs(q):
    return [str(q), list(q.parts), q.is_absolute(), q.drive, q.root]


def test_corpus_matrix(variants, ref, ctor, suffixes):
    out = {}
    for vname in ('original', 'guarded', 'guarded_unc'):
        ns = variants[vname]
        out[vname] = {}
        for cls in ('PureWindowsPath', 'PurePosixPath'):
            C, R = ns[cls], ref[cls]
            d = dict(ctor_cases=0, ctor_cold_mismatch=0, ctor_warm_mismatch=0,
                     join_cases=0, join_cold_mismatch=0, join_warm_mismatch=0, examples=[])
            for t in ctor:
                cold = obs(C(*t))
                p = C(*t); str(p); warm = obs(p)
                r = R(*t); str(r); rf = obs(r)
                d['ctor_cases'] += 1
                d['ctor_cold_mismatch'] += cold != rf
                d['ctor_warm_mismatch'] += warm != rf
                if (cold != rf or warm != rf) and len(d['examples']) < 5:
                    d['examples'].append(dict(kind='ctor', args=list(t), cold=cold, warm=warm, ref=rf))
                for s in suffixes:
                    cold = obs(C(*t).joinpath(*s))
                    p = C(*t); str(p); warm = obs(p.joinpath(*s))
                    r = R(*t); str(r); rf = obs(r.joinpath(*s))
                    d['join_cases'] += 1
                    d['join_cold_mismatch'] += cold != rf
                    d['join_warm_mismatch'] += warm != rf
                    if (cold != rf or warm != rf) and len(d['examples']) < 8:
                        d['examples'].append(dict(kind='join', args=list(t), suffix=list(s),
                                                  cold=cold, warm=warm, ref=rf))
            out[vname][cls] = d
    return out


def token_domain_matrix(variants, ref):
    out = {}
    for vname in ('original', 'guarded', 'guarded_unc'):
        ns = variants[vname]
        out[vname] = {}
        for cls, tok in (('PureWindowsPath', W), ('PurePosixPath', P)):
            C, R = ns[cls], ref[cls]
            for L in (2, 3):
                d = dict(cases=0, cold_vs_ref=0, warm_vs_ref=0, cold_vs_warm=0, examples=[])
                for args in itertools.product(tok, repeat=L):
                    for s in tok:
                        cold = obs(C(*args).joinpath(s))
                        p = C(*args)
                        str(p)
                        warm = obs(p.joinpath(s))
                        r = R(*args)
                        str(r)
                        rf = obs(r.joinpath(s))
                        d['cases'] += 1
                        bad = [cold != rf, warm != rf, cold != warm]
                        for key, flag in zip(('cold_vs_ref', 'warm_vs_ref', 'cold_vs_warm'), bad):
                            d[key] += flag
                        if any(bad) and len(d['examples']) < 4:
                            d['examples'].append(dict(args=list(args), suffix=s, cold=cold,
                                                      warm=warm, ref=rf))
                out[vname]['%s_L%d' % (cls, L)] = d
    return out


def chain_costs(variants, ref, n=64):
    chains = [('posix', 'PurePosixPath', '/a'), ('win_drive', 'PureWindowsPath', 'C:/a'),
              ('win_unc_share', 'PureWindowsPath', '//srv/share/a'),
              ('win_unc_device', 'PureWindowsPath', '//?/C:/a')]
    rows = []
    for vname in ('original', 'removal', 'guarded', 'guarded_unc'):
        ns = variants[vname]
        for cname, cls, start in chains:
            p = ns[cls](start)
            copies = 0
            for _ in range(n):
                str(p)
                copies += len(p._raw_paths)
                p = p.joinpath('b')
            r = ref[cls](start)
            for _ in range(n):
                r = r.joinpath('b')
            rows.append(dict(variant=vname, chain=cname, n=n, copies=copies,
                             raw_args_after_warm=len(p._raw_paths),
                             final_equals_removal=str(p) == str(r)))
    return rows


def main():
    pre_txt, pre_sha = read_checked(sys.argv[1], BLOBS['pre'])
    testdir = sys.argv[2]
    test_names = ('test_pathlib.py', 'test_join.py', 'test_join_posix.py', 'test_join_windows.py')
    test_hashes = {}
    for name in test_names:
        _, sha = read_checked(os.path.join(testdir, name), BLOBS[name])
        test_hashes[name] = sha

    variants = {name: compile_variant(name, src) for name, src in variant_sources(pre_txt)}
    ref = variants['removal']
    ctor, suffixes = extract_test_literals([os.path.join(testdir, n) for n in test_names])

    tcm = test_corpus_matrix(variants, ref, ctor, suffixes)
    tdm = token_domain_matrix(variants, ref)
    chains = chain_costs(variants, ref)

    def total(bucket, keys):
        return sum(bucket[c][k] for c in ('PureWindowsPath', 'PurePosixPath') for k in keys)

    tc_orig_bad = total(tcm['original'], ('ctor_warm_mismatch', 'join_warm_mismatch'))
    tc_guard_bad = total(tcm['guarded'], ('ctor_cold_mismatch', 'ctor_warm_mismatch',
                                         'join_cold_mismatch', 'join_warm_mismatch'))
    tc_unc_bad = total(tcm['guarded_unc'], ('ctor_cold_mismatch', 'ctor_warm_mismatch',
                                            'join_cold_mismatch', 'join_warm_mismatch'))
    td_guard_bad = sum(tdm['guarded'][c][k] for c in tdm['guarded']
                       for k in ('cold_vs_ref', 'warm_vs_ref'))
    td_unc_bad = sum(tdm['guarded_unc'][c][k] for c in tdm['guarded_unc']
                     for k in ('cold_vs_ref', 'warm_vs_ref'))
    td_orig_bad = sum(tdm['original'][c][k] for c in tdm['original']
                      for k in ('cold_vs_ref', 'warm_vs_ref'))

    verdict = dict(
        guarded_holds_on_T=tc_guard_bad == 0,
        guarded_holds_on_D=td_guard_bad == 0,
        original_fails_on_T=tc_orig_bad > 0,
        original_fails_on_D=td_orig_bad > 0,
        guarded_unc_accepted=(tc_unc_bad == 0 and td_unc_bad == 0),
        guarded_mismatch_total_T=tc_guard_bad,
        guarded_unc_mismatch_total_T=tc_unc_bad,
        original_mismatch_total_T=tc_orig_bad,
        guarded_mismatch_total_D=td_guard_bad,
        guarded_unc_mismatch_total_D=td_unc_bad,
        original_mismatch_total_D=td_orig_bad,
        line_status='CLOSED / SCOPED',
        boundary='guarded (no compression on any UNC-like drive) stands; complete-UNC relaxation rejected'
                 if tc_unc_bad + td_unc_bad > 0 else 'complete-UNC relaxation accepted',
    )

    out = dict(runtime=sys.version, python=sys.version.split()[0],
               inputs=dict(pre=dict(git_blob=BLOBS['pre'], sha256=pre_sha),
                           tests=dict((n, dict(git_blob=BLOBS[n], sha256=test_hashes[n]))
                                      for n in test_names)),
               extraction=dict(constructor_tuples=len(ctor), join_suffixes=len(suffixes)),
               test_corpus=tcm, token_domain=tdm, chains=chains, verdict=verdict)
    print(json.dumps(out, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
