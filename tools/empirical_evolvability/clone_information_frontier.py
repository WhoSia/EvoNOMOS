"""Native Git clone information tradeoff; authored DAG, no upstream replay."""
import hashlib
import json
import os
from pathlib import Path
import random
import subprocess
import tempfile

ARMS = {'full': [], 'shallow': ['--depth=1'], 'blobless': ['--filter=blob:none']}
EXPECTED = {'full': [True, True, True], 'shallow': [True, False, False], 'blobless': [True, True, False]}


def run():
    log = []
    with tempfile.TemporaryDirectory(prefix='evo-clone-') as d:
        base = Path(d)
        env = dict(os.environ, GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL='/dev/null',
                   GIT_TERMINAL_PROMPT='0', GIT_AUTHOR_NAME='Fixture', GIT_AUTHOR_EMAIL='fixture@example.invalid',
                   GIT_COMMITTER_NAME='Fixture', GIT_COMMITTER_EMAIL='fixture@example.invalid',
                   GIT_AUTHOR_DATE='2020-01-01T00:00:00+00:00', GIT_COMMITTER_DATE='2020-01-01T00:00:00+00:00', LC_ALL='C')
        def git(cwd, *args, ok=True, binary=False):
            p = subprocess.run(['git', *args], cwd=cwd, env=env, capture_output=True, timeout=20)
            row = dict(cwd=str(Path(cwd).relative_to(base)), argv=['git', *args], exit=p.returncode,
                       stderr=p.stderr.decode('utf-8', 'replace'), stdout_sha256=hashlib.sha256(p.stdout).hexdigest())
            if binary:
                row['stdout_bytes'] = len(p.stdout)
            else:
                row['stdout'] = p.stdout.decode('utf-8','replace')
            log.append(row)
            if ok and p.returncode:
                raise RuntimeError(row)
            return p
        origin = base/'origin'
        origin.mkdir()
        git(origin, 'init', '-b', 'main')
        git(origin, 'config', 'uploadpack.allowFilter', 'true')
        git(origin, 'config', 'uploadpack.allowAnySHA1InWant', 'true')
        rng = random.Random(5104)
        payloads = {}
        def commit(label):
            data = rng.randbytes(65536)
            payloads[label] = hashlib.sha256(data).hexdigest()
            (origin/'payload.bin').write_bytes(data)
            (origin/'marker.txt').write_text(label+'\n', encoding='ascii')
            git(origin, 'add', '.')
            git(origin, 'commit', '-m', label)
            return git(origin, 'rev-parse', 'HEAD').stdout.decode().strip()
        root = commit('root')
        for i in range(1, 5):
            main = commit('main-'+str(i))
        git(origin, 'checkout', '-b', 'topic', root)
        for i in range(1, 5):
            topic = commit('topic-'+str(i))
        git(origin, 'checkout', 'main')
        def inventory(path):
            files = [p for p in (path/'.git/objects').rglob('*') if p.is_file()]
            lines = git(path, 'cat-file', '--batch-all-objects', '--batch-check=%(objecttype)').stdout.decode().splitlines()
            return dict(object_store_bytes=sum(p.stat().st_size for p in files),
                        counts={kind:lines.count(kind) for kind in ('commit','tree','blob','tag')})
        rows = {}
        for arm, opts in ARMS.items():
            git(base, 'clone', '--no-single-branch', '--no-tags', *opts, origin.as_uri(), arm)
            p = base/arm
            assert git(p, 'rev-parse', 'origin/topic').stdout.decode().strip() == topic
            assert git(p, 'rev-parse', 'HEAD').stdout.decode().strip() == main
            rows[arm] = {'initial':inventory(p)}
        def probe(path):
            current = hashlib.sha256((path/'payload.bin').read_bytes()).hexdigest() == payloads['main-4'] and (path/'marker.txt').read_text()=='main-4\n'
            m = git(path,'merge-base','HEAD','origin/topic',ok=False)
            b = git(path,'show',root+':payload.bin',ok=False,binary=True)
            return dict(pass_vector=[current, m.returncode==0 and m.stdout.decode().strip()==root,
                                     b.returncode==0 and hashlib.sha256(b.stdout).hexdigest()==payloads['root']],
                        merge_base_exit=m.returncode, root_content_exit=b.returncode)
        hidden = base/'offline-origin'
        origin.rename(hidden)
        try:
            assert not origin.exists()
            for arm in ARMS:
                p = base/arm
                rows[arm]['offline']=probe(p)
                rows[arm]['offline_inventory']=inventory(p)
        finally:
            hidden.rename(origin)
        for arm in ARMS:
            p = base/arm
            if arm=='shallow':
                git(p, 'fetch', '--unshallow', 'origin')
            rows[arm]['online']=probe(p)
            rows[arm]['after_recovery']=inventory(p)
        mismatches=[arm for arm,r in rows.items() if r['offline']['pass_vector']!=EXPECTED[arm] or r['online']['pass_vector']!=[True]*3]
        result=dict(version=git(base,'--version').stdout.decode().strip(), fixture=dict(root=root,main=main,topic=topic,payload_sha256=payloads), rows=rows, mismatches=mismatches, commands=log)
        print(json.dumps(result, indent=2,sort_keys=True))
        assert not mismatches

if __name__=='__main__':
    run()
