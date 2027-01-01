# HTTPX baseline harness — exposed development case
Source: encode/httpx base eba29da632c3a0fce55a54fc18cd6b147db43726.
Provider httpx/dispatch/http11.py; client httpx/dispatch/connection.py.
This case is already exposed and cannot be used as a blind holdout.

Proposed commands, to run only after authorized source/dependencies are available:
```
git clone https://github.com/encode/httpx.git httpx-baseline
git -C httpx-baseline checkout --detach eba29da632c3a0fce55a54fc18cd6b147db43726
git -C httpx-baseline rev-parse HEAD
git -C httpx-baseline status --porcelain
python -m pytest --collect-only -q
python -m pytest -q
```
Run the final two commands with working directory httpx-baseline, in an isolated
environment with dependencies from the pinned revision; record interpreter, package
lock, command, exit code, stdout/stderr and hash. Network dependencies, exact Python
compatibility, test collection and command success are UNMEASURED. Do not install
unknown versions silently or count a collection failure as a passing suite.

| Observation | Metric | Pass / hold |
| --- | --- | --- |
| Baseline identity | full SHA, clean status | expected SHA and no changes / HOLD |
| Suite | collected count and exit status | >0 collected and exit 0 / HOLD |
| Old contract | documented API plus targeted boundary assertions | both arms same outputs/exceptions / HOLD |
| Initial intervention | changed paths, added/deleted lines, test changes | measure separately; UNMEASURED |
| Future events | paired files/lines under identical requirements | unknown/invalid => INCONCLUSIVE |
| Regression risk | retained test cases and failures | coverage proxy only; UNMEASURED |
| Cognitive cost | independently observed human time | UNMEASURED; never infer from lines |

No source checkout, tests, interface patch, or valid-arm comparison was executed in
this record. A development replay may inform a new protocol, not a blinded result.
