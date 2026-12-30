# K1 preseal — does a provider-only change ripple to its static importers in real histories?

Sealed 2026-12-30 before any analysis run. Exploratory boundary test for candidate 1 of the 2026-12-30
paper hunt. No claim-gate change: C2 HYPOTHESIS, C5 BLOCKED, LAW-R2 HOLD.

## Why this test
`tools/empirical_evolvability/interface_coupling_signflip` (2d1f3b3) derived "DIP beats concrete coupling iff
r > 1/(k+1)" from one assumption: a provider-specific change costs every module that transitively imports the
provider (concrete: k+1 files, dip: 1 file). The threshold comes from the local difference (k) against the
global difference (1); contract-wide propagation cancels. The protocol called that cost "affected files /
regression tests to rerun". If the same law is to speak about *edit* cost (files a maintainer actually changes),
the static importers of a changed provider must actually be co-modified. With realized co-modification rate rho,
the edit-cost threshold is r* = 1/(1 + rho*k) instead of 1/(k+1).

## Claim under test (H1)
In real Python repositories, when a commit changes an implementation module F (a module defining a subclass of
an in-repo interface class) without changing that interface's module and without changing F's public
signatures, the non-test modules that directly import F are co-modified in the same commit at rate rho >= 0.5.

## Inputs (pinned)
| repo | HEAD |
| --- | --- |
| encode/httpx | e347fb5e93b91f7cf63a575f595f33db8d90fe20 |
| psf/requests | c184a0aa7339f34552864ca8adcd1b9b5191e9ea |
| pallets/werkzeug | 8c997aa1b7b7ebdf837be46896f26e1ac5d57ef9 |
| Textualize/rich | 7d1483398facc2a90e7dd247cf5a355980fb2d97 |
| pallets/click | fb0a8e1a6283e5267478120a6cc0a01909fff3b0 |

Window: the most recent 1,500 first-parent non-merge commits of each HEAD (all, if fewer).

## Definitions
- Module name: path with a leading `src/` removed, `.py` removed, `/` -> `.`, trailing `.__init__` removed.
- Test file: a path segment `tests`/`test`/`testing`, a file `test_*.py`, `*_test.py` or `conftest.py`.
- Interface class (module G, at parent commit p): a class with a method decorated `abstractmethod` (any
  spelling), or a method whose body (after an optional docstring) is one `raise NotImplementedError[(...)]`,
  or a base spelled `Protocol`/`typing.Protocol`/`ABC`/`abc.ABC`.
- Implementation module F: a module (F != G) with a class whose base resolves, through F's own
  `from ... import X` / `import ... as` statements (absolute or relative), to an interface class in G.
- Direct importer of F: an in-repo module whose `import`/`from` statement resolves to F's module name.
- Public signature set of F: top-level public functions and classes, and public methods plus `__init__` of
  top-level classes, each as (qualname, positional/kw-only/var argument names, default counts).
- Event (c, F): c modifies F (status M); no interface module of F is modified in c; F's public signature set is
  equal at p and c; F has >= 1 non-test direct importer at p.
- Pair: (event, non-test importer). Co-modified: the importer path is modified in c.

## Measures
- rho = co-modified pairs / pairs, Wilson 95% interval (z = 1.96).
- Event-cluster bootstrap 95% interval of rho: 2,000 resamples of events, seed 20261230.
- Event-level: share of events with any co-modified client; mean per-event fraction.
- Control: per event, the same number of non-test non-importer in-repo modules (not F) drawn with
  random.Random(20261230 + event index); control co-modification rate.
- Test importers: co-modification rate reported, not judged.
- Derived: r*_edit = 1/(1 + rho*k) at the median client count k, against 1/(k+1).

## Verdict
- PASS: Wilson lower bound >= 0.5 and bootstrap lower bound >= 0.5.
- FALSIFIED: Wilson upper bound < 0.5 and bootstrap upper bound < 0.5.
- INCONCLUSIVE: anything else, or fewer than 30 events.

Stopping rule: one run of the sealed harness; no tuning after the first result; failed predictions kept.

## Limits
Static AST import graph; co-modification is a changed-file finding, not a finding about necessary files;
commit granularity varies by project (squash merges, release commits); five repos chosen by the researcher
for having interface/implementation splits, not sampled; no maintainer time.
