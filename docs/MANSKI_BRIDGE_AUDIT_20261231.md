# Manski partial identification and constructed-to-field bridge audit (2026-12-31)

Classification: **READ_ONLY_AUDIT** — frozen already-committed results only; no new data, no
git-history re-scan, no confirmatory run; exploratory; no claim gate changes (C2 HYPOTHESIS, C5
BLOCKED, LAW-R2 HOLD). The field verdicts stay **INSUFFICIENT_COHORT** (Python 3/5 eligible, Go
2/5) and are not promoted here. Harness `tools/empirical_evolvability/manski_bridge_audit/`
(protocol sealed in `protocol.txt` before the harness existed; `result.json` is its only output).

## Question
A sparse field cohort (k = 5 eligible interface-insertion interventions over 3 repos and 2
languages) is below the sealed cohort minimum. What can be stated honestly about the before/after
effect, and does the constructed benchmark's covariate grid support a bridge to it?

## Frozen inputs (full sha256 in result.json)
- `interface_insertion_cochange/result.json` (Python scan) `a7501e426f4de639…b91dbb3f`
- `interface_insertion_go_cochange/result.json` (Go scan) `31d6613eedafb7ed…553fd42c`
- `constructed_interface_intervention/result.json` (constructed grid) `18210066a47a4030…77d01b2a74`

Validation: eligibility recomputed from the event lists matches the published summaries (Python 6
found / 3 eligible; Go 3 found / 2 eligible); stats counts, published q values (mean cost/k per
specific event) and k = |clients| agree with zero mismatch.

## Manski bounds (no assumptions; joint probabilities q_ty = P(T=t, Y=y))
Y = 1{cost >= 1} (the specific event touched at least one client package), T = 1 in the after
window. `L = q11 − q01 − P(T=1)`, `U = q11 + P(T=0) − q01`, width `U − L = 1` identically.
The DeepSeek 5R draft printed `q_10` in place of `q_01`; the negative control shows that variant
keeps width 1 but misses the true ATE in 25.8% of 50,000 random potential-outcome tables, while
the exact bound contains it in 100% and is attained at b=1,c=0 (L) and b=0,c=1 (U). Conditional
risks P(Y=1|T=t) are not a lower bound either (p=.8, a=.9, b=1, c=0, d=.1: L_cond = 0 > ATE = −0.1).
Finite-sample outer bound: two-sided Clopper–Pearson at alpha = 0.05, Bonferroni alpha/(3k) per
proportion (q11, q01, P(T=1); P(T=0) = 1 − P(T=1) mirrored).

| cohort (repo `provider`) | lang | k | n | n11 | n01 | n1 | plug-in ATE | point [L, U] | CP outer [L, U] |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| httpx `httpx/dispatch/http2.py` | python | 1 | 22 | 1 | 7 | 4 | −0.1389 | [−0.4545, +0.5455] | [−1.1570, +1.2238] |
| httpx `httpx/_transports/asgi.py` | python | 2 | 13 | 1 | 1 | 6 | +0.0238 | [−0.4615, +0.5385] | [−1.3441, +1.3892] |
| httpx `httpx/_transports/wsgi.py` | python | 2 | 12 | 0 | 2 | 5 | −0.2857 | [−0.5833, +0.4167] | [−1.4491, +1.3274] |
| echo `.` | go | 3 | 41 | 3 | 12 | 21 | −0.4571 | [−0.7317, +0.2683] | [−1.2636, +0.8716] |
| testify `assert` | go | 3 | 47 | 0 | 0 | 16 | +0.0000 | [−0.3404, +0.6596] | [−0.6912, +0.9690] |

**Pooled over k = 5 cohorts**: point interval **[−0.5143, +0.4857]** (width 1.0000, contains 0);
plug-in mean −0.1716; Clopper–Pearson outer interval [−1.1810, +1.1562] (width 2.3372). Every
cohort's point interval contains 0: without an exchangeability assumption the sparse cohort
identifies nothing narrower than a width-1 region.

## Bridge checks (thresholds pre-registered in protocol.txt)
| check | result | value |
| --- | --- | --- |
| common support k | **FAIL** | 3/5: field k = 1,2,2 in grid {1,2,4,8}; echo, testify k=3 outside; constructed k=4,8 have no field counterpart |
| common support r | pass | 5/5 r_hat in [0,1] (0.6875, 0.5909, 0.6000, 0.5125, 0.7581) |
| SMD k (<= 0.25) | **FAIL** | 0.788 (constructed 3.750±2.681 vs field 2.200±0.748) |
| SMD r (<= 0.25) | **FAIL** | −0.561 (constructed 0.500±0.316 vs field 0.630±0.085) |
| leave-one-repo-out, delta q | pass | full −0.1157; drop httpx −0.1187, drop echo −0.0853, drop testify −0.1446; all negative |
| leave-one-repo-out, binary | pass | full −0.1716; drop httpx −0.2286, drop echo −0.1002, drop testify −0.2145; all negative |
| pooled Manski excludes 0 | **FAIL** | point [−0.5143, +0.4857] contains 0 |

**delta-sensitivity** on theta_S = mean delta q_specific = −0.1157: corridor [theta_S − delta,
theta_S + delta]. delta = 0.10 gives [−0.2157, −0.0157] (excludes 0); delta = 0.15 gives
[−0.2657, +0.0343] (contains 0). Breakdown **delta\* = |theta_S| = 0.1157**: the sign survives an
unmeasured shift below 0.1157 and is overturned at 0.1157.

**Constructed sign agreement (exploratory)**: constructed analytic dip−concrete edit difference
1 − r(k+1) (max abs deviation over the 88 dip cells: 8.9e−16) predicts negative iff r_hat >
1/(k+1); observed sign of delta q: 3 agree (http2, wsgi, echo), 1 disagree (asgi, +0.0119), 1 tie
(testify, 0).

## Verdict
**BRIDGE_GAP** (4 of 7 pre-registered checks fail). The constructed grid cannot be bridged to the
field cohort: k support and covariate balance fail, and the no-assumption identified set contains 0.
The leave-one-repo-out sign (negative) is stable only as a description of these 5 cohorts. No
promotion: field verdicts stay INSUFFICIENT_COHORT, C2 HYPOTHESIS, C5 BLOCKED, LAW-R2 HOLD. This
is not evidence against C2 — it is what a 5-cohort sparse field set can honestly identify.

## Reproduce
`cd tools/empirical_evolvability/manski_bridge_audit && go run . > result.json`
(go1.23.4; `go vet ./...` clean; `go test ./...` 16 tests OK).

## Addendum 2027-01-01 (Q321): MTR(delta) violation-budget frontier (exploratory)
Same frozen inputs and counts, no new check, no verdict change. Under monotone treatment response
in the C2 direction, MTR(delta): at most a fraction delta of units have Y(1) > Y(0), the sharp
identified set is [L_none, min(delta, U_none)] with L_none = -(q01 + q10), U_none = q11 + q00.
Pooled upper(delta) = mean_i min(delta, U_i); the breakdown point delta* = U_none = 1 - q01 - q10
is the violator fraction at which the upper bound reaches the no-assumption U. Per cohort delta*:
6/11 (http2), 7/13 (asgi), 5/12 (wsgi), 11/41 (echo), 31/47 (testify); pooled delta* = 0.6596
(testify). At delta = 0 the pooled set is [-0.5143, 0]; every MTR(delta) set contains 0, so the
frontier identifies no strict sign. `go run . -frontier > frontier.json` (result.json unchanged).
