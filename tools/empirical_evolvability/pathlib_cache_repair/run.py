"""Pathlib warm-cache repair — guarded compression against the cache-free reference.

Run from this folder: python3.14 run.py PRE POST
PRE and POST are python/cpython Lib/pathlib/__init__.py at the sealed git blobs.
Prints the result JSON to stdout. Standard library only.
"""
import ast, hashlib, itertools, json, ntpath, os, posixpath, sys, threading
from collections.abc import Sequence
from itertools import chain

BLOBS = ('6c07cd9ab010ad57bf5670e3900b35aca9ac3b46',
         '51359cec8b0f9e28452641c9185a62d9478066e1')
W = ['', '.', 'a', 'a:b', 'C:', 'c:', 'C:a', 'C:/', 'D:', '/', '//', '//s', '//s/h',
     '//s/h/', '//?/', '//?/C:', '//?/UNC', '//?/UNC/s', '//./', '\\\\.\\x', ' ']
P = ['', '.', '..', '/', '//', '///', '//a', 'a', 'a/', 'a//b']


def read(path, expected):
    b = open(path, 'rb').read()
    got = hashlib.sha1(b'blob %d\0' % len(b) + b).hexdigest()
    assert got == expected, (path, got, expected)
    return b.decode(), hashlib.sha256(b).hexdigest()


def replace_once(s, a, b):
    assert s.count(a) == 1, a
    return s.replace(a, b)


def variant_sources(pre, post):
    yield 'original', pre
    yield 'removal', post
    yield 'replacement', replace_once(
        pre, '            paths.clear()\n            paths.append(path)\n',
        '            self._raw_paths = [path]\n')
    guard = ("            path = self.parser.join(*paths)\n"
             "            # Cache the joined path only when the drive is not UNC-like.\n"
             "            if not self.parser.splitroot(path)[0].startswith(('//', '\\\\')):\n"
             "                paths.clear()\n"
             "                paths.append(path)\n"
             "            return path\n")
    yield 'guarded', replace_once(
        pre,
        "            path = self.parser.join(*paths)\n"
        "            # Cache the joined path.\n"
        "            paths.clear()\n"
        "            paths.append(path)\n"
        "            return path\n",
        guard)


def compile_variant(name, source):
    tree = ast.parse(source)
    classes = [n for n in tree.body if isinstance(n, ast.ClassDef)
               and n.name in ('_PathParents', 'PurePath', 'PurePosixPath', 'PureWindowsPath')]
    assert len(classes) == 4
    ns = dict(os=os, ntpath=ntpath, posixpath=posixpath, sys=sys, Sequence=Sequence,
              chain=chain, _raw_lock=threading.RLock(), __name__='pathlib_extract_' + name)
    exec(compile(ast.Module(body=classes, type_ignores=[]), ns['__name__'], 'exec'), ns)
    return ns


def obs(q):
    return [str(q), list(q.parts), q.is_absolute(), q.drive, q.root]


def main():
    pre_txt, pre_sha = read(sys.argv[1], BLOBS[0])
    post_txt, post_sha = read(sys.argv[2], BLOBS[1])
    variants = {name: compile_variant(name, src) for name, src in variant_sources(pre_txt, post_txt)}
    ref_ns = variants['removal']
    matrix = {}
    for vname, ns in variants.items():
        by_cls = {}
        for cls, tok in (('PureWindowsPath', W), ('PurePosixPath', P)):
            C, R = ns[cls], ref_ns[cls]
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
                        ref = obs(r.joinpath(s))
                        d['cases'] += 1
                        bad = [cold != ref, warm != ref, cold != warm]
                        for key, b in zip(('cold_vs_ref', 'warm_vs_ref', 'cold_vs_warm'), bad):
                            d[key] += b
                        if any(bad) and len(d['examples']) < 5:
                            d['examples'].append(dict(args=list(args), suffix=s, cold=cold,
                                                      warm=warm, ref=ref))
                by_cls['%s_L%d' % (cls, L)] = d
        matrix[vname] = by_cls

    n = 256
    chains = [('posix', 'PurePosixPath', '/a'), ('win_drive', 'PureWindowsPath', 'C:/a'),
              ('win_unc', 'PureWindowsPath', '//srv/share/a')]
    cost = []
    for vname, ns in variants.items():
        for cname, cls, start in chains:
            p = ns[cls](start)
            copies = 0
            for _ in range(n):
                str(p)
                copies += len(p._raw_paths)
                p = p.joinpath('b')
            final = str(p)
            r = ref_ns[cls](start)
            for _ in range(n):
                r = r.joinpath('b')
            cost.append(dict(variant=vname, chain=cname, n=n, copies=copies,
                             raw_args_after_warm=len(p._raw_paths), final=final,
                             final_equals_removal=final == str(r)))
    out = dict(runtime=sys.version, python=sys.version.split()[0], source_blobs=BLOBS,
               inputs=dict(pre_sha256=pre_sha, post_sha256=post_sha),
               variants=list(variants), matrix=matrix, cost=cost)
    print(json.dumps(out, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
