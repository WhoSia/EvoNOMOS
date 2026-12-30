# K2 preseal — does a static AST import closure miss modules that load at runtime?

Sealed 2026-12-30 before any analysis run, after K1 was FALSIFIED. Exploratory boundary test for candidate 2
of the paper hunt. No claim-gate change: C2 HYPOTHESIS, C5 BLOCKED, LAW-R2 HOLD.

## Why this test
`runtime_import_closure_signflip` (a1d1777b) showed on generated fixtures that one dynamic `importlib` edge
moved a sign-flip threshold from 1/(k+2) to 1/(k+1). Static import graphs are the input of propagation-cost
and DSM metrics. If real code loads modules that the static closure does not contain, those metrics are
computed on the wrong graph in a way that is not fixed by adding edges by hand.

## Claim under test (H2)
For public pure-Python CPython standard-library modules, importing the module in a fresh interpreter loads at
least one module that is not in its static AST import closure ("runtime-only") for at least 10% of modules.

## Population (pinned at run time and recorded)
`sys.stdlib_module_names` of the running interpreter, keeping names that do not start with `_`, have a `.py`
file or a package `__init__.py` under `sysconfig.get_paths()["stdlib"]`, and are not in the exclusion list
{antigravity, this, idlelib, turtledemo, tkinter, turtle, test, ensurepip, lib2to3, pydoc_data}
(side effects, display or test packages). Interpreter: `python3 -I -S`.

## Definitions
- Static closure of M: every module statement-level or nested `import`/`from` anywhere in a file, resolved to a
  dotted name (relative imports resolved; `import a.b` adds `a` and `a.b`; `from a import b` adds `a` and
  `a.b` when `a.b` is a module file), followed transitively through stdlib `.py` files. Names without a file
  (built-in or extension modules) are leaves.
- Runtime set of M: `set(sys.modules)` after `import M` minus the set before, in a subprocess
  (`python3 -I -S`, 20 s timeout). A failed import is recorded and excluded.
- Runtime-only set: runtime set minus static closure minus M itself.
- Over-approximation ratio: |static closure| / max(1, |runtime set|).

## Verdict (H2)
Share s = modules with a non-empty runtime-only set / modules imported successfully, Wilson 95%.
- PASS: Wilson lower bound >= 0.10.
- FALSIFIED: Wilson upper bound < 0.10.
- INCONCLUSIVE: otherwise, or fewer than 60 modules.
Reported, not judged: median over-approximation ratio; the most frequent runtime-only names; which
mechanism explains each of the ten most frequent runtime-only names (read from source by hand afterwards and
labeled exploratory).

Stopping rule: one run; no tuning after the first result; failed imports kept in the output.

## Limits
One interpreter build (its stdlib directory carries a vendor modification notice; the file list hash is
recorded); import-time behavior only, not call-time imports executed later; the stdlib is not an application
codebase; no edit or maintainer cost.

## Defect amendment (2026-12-30, after the first run, before the rerun)
The first run's probe imported `json` before taking the `sys.modules` baseline, so `json` and everything it
loads (`re`, `enum`, `functools`, ...) were invisible in every runtime set (for example `import json` itself
showed 0 new modules). Found while reading K3's inputs. The probe now takes the baseline with only `sys`
imported and prints with `repr`. The first run's output stays committed as `k2_result.json` (defective);
the rerun writes `k2b_result.json` under the same verdict rule, population and timeout. No other change.
