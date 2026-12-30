# K1b preseal — are indirect importers co-modified less than direct ones?

Sealed 2026-12-31 before the first run. Exploratory follow-up to objection 1 in REPORT.md. The K1 result
(56/292 direct pairs) was already seen; no indirect-importer number was. No claim-gate change: C2 HYPOTHESIS,
C5 BLOCKED, LAW-R2 HOLD. The K1 verdict is not reopened.

## Question
K1 counted direct importers only, while the sign-flip cost model charges every transitive importer. REPORT.md
assumes, without measuring, that indirect importers are co-modified less often.

## Method
Same five repositories, pinned HEADs, window and events as K1 (`k1_result.json`). Import graph at the parent
commit, built by K1's `snapshot`. Indirect importer: a non-test module that reaches F through two or more
import edges and does not import F directly. Measures: indirect co-modification rate, direct rate (must
reproduce 56/292), whole-closure rate, event-cluster bootstrap 95% intervals (2,000, seed 20261230), median
closure size, and a control of equally many non-test modules outside the closure where enough exist.

## What refutes the assumption
An indirect rate at or above the direct rate (0.192). The assumption is supported only if the bootstrap upper
bound of the indirect rate is below the bootstrap lower bound of the direct rate. Otherwise: undecided.

## Limits
Static imports; a package `__init__` re-export widens the closure; co-modification is not necessity;
five researcher-chosen repositories, events concentrated in httpx.
