# Manski partial identification + bridge audit — research note

2026-12-31 (Q283). READ_ONLY_AUDIT: frozen field scans and the constructed grid are re-read, not re-run; no new data and no claim-gate change (C2 HYPOTHESIS, C5 BLOCKED, LAW-R2 HOLD). Protocol `protocol.txt` (e0d8d4a, committed before the harness). Harness + tests (3da82dd, 27 commits, one file each, <=100 lines). Result `result.json` (ffc914c), report `docs/MANSKI_BRIDGE_AUDIT_20261231.md`. Inbox unchecked.

## Why
The DeepSeek 5R review proposed two honest updates for the sparse natural-experiment line (Python 6/3, Go 3/2 eligible): Manski partial-identification bounds instead of a pooled verdict, and a constructed-to-field bridge audit (common support, SMD, leave-one-repo-out, delta-sensitivity). This folder implements both read-only on the frozen results.

## What was computed
- Manski (1990) no-assumption ATE bounds on the binary outcome Y = 1{cost >= 1} and T = 1{after window} per eligible cohort, with joint q_ty = P(T=t,Y=y): L = q11 - q01 - P(T=1), U = q11 + P(T=0) - q01, width 1 identically.
- The DeepSeek draft's q_10 was a typo: with q_10 the width stays 1 but the true ATE is missed in ~26% of random potential-outcome tables; conditional risks fail too. Negative controls in manski_test.go.
- Clopper-Pearson outer bound: alpha = 0.05, Bonferroni alpha/(3k) over the 3 proportions per cohort; pooled point and outer intervals are means of per-cohort endpoints.
- Bridge checks against the constructed 88-cell dip-concrete grid: k/r support, SMD (population SD), leave-one-repo-out sign on delta q and on the binary plug-in difference, delta-sensitivity corridor [theta_S - delta, theta_S + delta] with breakdown |theta_S|, exploratory constructed sign agreement.

## Result
- Pooled Manski point [-0.5143, +0.4857] (width 1.0000, contains 0); plug-in mean -0.1716; CP outer [-1.1810, +1.1562]. All 5 cohorts' point intervals contain 0.
- Support k 3/5 (echo, testify k=3 outside the grid); r 5/5. SMD k 0.788, SMD r -0.561 — neither balanced.
- LOO delta q: full -0.1157, range [-0.1446, -0.0853], all negative (stable). Binary: full -0.1716, range [-0.2286, -0.1002], all negative.
- delta* = 0.1157; the corridor excludes 0 up to delta = 0.10 and covers 0 from 0.15.
- Sign agreement: 3 agree, 1 disagree (asgi), 1 tie (testify).
- Verdict BRIDGE_GAP (4 of 7 checks fail). Field verdicts remain INSUFFICIENT_COHORT; nothing is promoted.

## Tests run
`go vet ./...` clean; `go test ./...` 16 tests OK (width identity, extremes, q_10 typo MC, full potential-outcome MC, CP values/monotonicity/symmetry, CP coverage MC, pooling union bound, LOO, SMD/support, sensitivity, sign agreement, audit on frozen inputs, determinism).

## Limits
Read-only and exploratory; inputs are the frozen published results; the binary outcome and the r_hat mapping are our operationalisation; the constructed grid has a symmetric root and no field k=3 cell; no re-scan of git history; no claim-gate change.

## Addendum 2027-01-01 (Q321): MTR(delta) breakdown frontier
`frontier.go` + `frontier_sweep.go` add an exploratory violation-budget frontier on the same frozen cohort: under MTR(delta) (at most fraction delta of units have Y(1) > Y(0), the C2 direction) the sharp set is [L_none, min(delta, U_none)], so pooled upper(delta) = mean_i min(delta, U_i) and breakdown delta* = U_none = q11 + q00 = 1 - (q01 + q10) (exact rational from counts, math/big). Per-cohort delta*: 6/11, 7/13, 5/12, 11/41, 31/47; pooled 0.6596 (testify). delta = 0 gives pooled upper 0, and every MTR(delta) set contains 0 (L_none <= 0 <= upper). No check is added: verdict stays BRIDGE_GAP, field verdicts INSUFFICIENT_COHORT; result.json is unchanged and the frontier is emitted by `go run . -frontier > frontier.json` (23 tests OK).
