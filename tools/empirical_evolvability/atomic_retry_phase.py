"""POSIX atomicwrites 1.4.0: actual rename/fsync with injected sync exceptions.
Intervening writer is serial, not concurrent read-modify-write.
Usage: python atomic_retry_phase.py /path/to/exact/atomicwrites/__init__.py
"""
import errno
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

SOURCE_BLOB = '623826ee131b9ec0b0edd872e8a8e4f1e9f4bb56'
source = Path(sys.argv[1])
b = source.read_bytes()
assert hashlib.sha1(b'blob ' + str(len(b)).encode() + b'\0' + b).hexdigest() == SOURCE_BLOB
assert os.name == 'posix'
spec = importlib.util.spec_from_file_location('atomicwrites_upstream', source)
aw = importlib.util.module_from_spec(spec)
spec.loader.exec_module(aw)
assert aw.__version__ == '1.4.0'

class PhaseWriter(aw.AtomicWriter):
    """Standard phase-aware rival; observes successful rename."""
    published = False
    def commit(self, f):
        assert self._overwrite
        os.rename(f.name, self._path)
        self.published = True
        aw._sync_directory(os.path.normpath(os.path.dirname(self._path)))


def run(arm, phase, other):
    with tempfile.TemporaryDirectory(prefix='evonomos-retry-') as d:
        p = Path(d) / 'counter'
        p.write_text('0', encoding='ascii')
        desired = 1
        def read():
            return int(p.read_text(encoding='ascii'))
        def write(v):
            with aw.atomic_write(p, overwrite=True, encoding='ascii') as f:
                f.write(str(v))
        writer = (PhaseWriter if arm == 'phase' else aw.AtomicWriter)(p, overwrite=True, encoding='ascii')
        err = None
        def fault(*args, **kwargs):
            raise OSError(errno.EIO, 'injected sync failure')
        target = '_proper_fsync' if phase == 'early' else '_sync_directory'
        with patch.object(aw, target, side_effect=fault) as injection:
            try:
                with writer.open() as f:
                    f.write(str(desired))
            except OSError as e:
                err = [type(e).__name__, e.errno, e.strerror]
            assert injection.call_count == 1
        after_failure = read()
        if other:
            write(read()+1)
        observed = read()
        if arm == 'naive':
            write(observed+1)
            action = 'increment'
        elif arm == 'readback':
            if observed == desired:
                aw._sync_directory(d)
                action = 'resync_only'
            else:
                write(observed+1)
                action = 'increment'
        elif arm == 'fixed':
            write(desired)
            action = 'replay_fixed_payload'
        elif arm == 'phase':
            if writer.published:
                aw._sync_directory(d)
                action = 'resync_only'
            else:
                write(observed+1)
                action = 'increment'
        else:
            raise AssertionError(arm)
        final = read()
        leftovers = sorted(x.name for x in Path(d).iterdir() if x != p)
        return dict(arm=arm, phase=phase, other=other, error=err,
                    after_failure=after_failure, observed=observed,
                    published=writer.published if arm=='phase' else None,
                    action=action, final=final, expected=1+int(other),
                    passed=final==1+int(other), leftovers=leftovers,
                    sync_ack=True)  # return success, not crash durability


def main():
    rows = [run(a, p, o) for a in ('naive','readback','fixed','phase')
            for p in ('early','late') for o in (False,True)]
    mismatches = []
    for r in rows:
        a,p,o = r['arm'],r['phase'],r['other']
        expected = {'naive':p=='early','readback':not o,'fixed':not o,'phase':True}[a]
        if (r['passed'] != expected or r['error'] != ['OSError',errno.EIO,'injected sync failure']
            or r['leftovers'] or r['after_failure'] != int(p=='late') or not r['sync_ack']):
            mismatches.append(r)
    a = next(r for r in rows if r['arm']=='readback' and r['phase']=='early' and r['other'])
    b = next(r for r in rows if r['arm']=='readback' and r['phase']=='late' and not r['other'])
    collision = (a['error'],a['observed']) == (b['error'],b['observed']) and a['expected'] != b['expected']
    print(json.dumps(dict(rows=rows, observation_collision=collision,
                          mismatches=mismatches), sort_keys=True, indent=2))
    assert collision and not mismatches

if __name__ == '__main__':
    main()
