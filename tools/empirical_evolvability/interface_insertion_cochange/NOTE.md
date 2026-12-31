# Interface insertion co-change — research note

2026-12-31 (DSP-078). Natural-experiment test of the C2 mechanism on real histories; no claim-gate change (C2 HYPOTHESIS, C5 BLOCKED, LAW-R2 HOLD). Protocol `protocol.txt` (90b7034, sealed before the run). Harness + tests `run.py`, `test_run.py` (44a632a). Result `result.json`, receipt `receipt.json`. Inbox unchecked (Notion inbox not read in this run).

## Result — INSUFFICIENT_COHORT
- Seven subjects (httpx, requests, werkzeug, rich, click, pluggy, dateutil), full first-parent non-merge history, 6,866 commits, 84 s.
- Interface insertions found: 6, all in httpx, from 2 commits (`e95111ac` dispatch/base.py, `1a6e254f` _transports/base.py). The other six projects: 0.
- Eligible (>= 3 signature-preserving provider changes in both 40-commit windows): 3 (< 5). By the sealed stopping rule H1 and H2 are INSUFFICIENT_COHORT and no pooled number is interpreted. Per-intervention rates are in `result.json` only.

## Verdict and next step
The real-scale C2 sign-flip test cannot be run as a before/after natural experiment on this cohort: projects of this size almost never insert a separate-module interface over an existing provider. Not retried on new subjects in this cycle (stopping rule). Candidate next design, not sealed: a constructed intervention (mechanical DIP refactor of one real provider, behavior-equal under its own test suite, then replay of its later history), which does not depend on projects having made the change.

## Tests run
- `python3 -m unittest -v test_run` → 4 tests OK.
- `python3 tools/audit/verify_empirical_receipts.py --self-test` → see receipt.

## Limits
`--no-merges` drops changes carried by merge commits (requests and werkzeug merge heavily). Interface detection is syntactic (K1 rules). Observational; co-modified is not required-to-modify. httpx only.
