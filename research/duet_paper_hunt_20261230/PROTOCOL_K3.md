# K3 preseal — does the static graph at least rank modules the way the runtime graph does?

Sealed 2026-12-30 after K2 (FALSIFIED: runtime-only modules are rare, static closure is a 37x
over-approximation at the median). K3 reuses K2's per-module rows (`k2_result.json`, sha256
5207a91a…caf72d). Those rows were generated before this file, but the rank statistics below had not been
computed; this is a sealed test on already-produced data and is labeled exploratory for that reason.

## Claim under test (H3)
MacCormack-style propagation cost needs only the *relative* reach of modules. Even if the static AST closure
over-approximates, it preserves the ranking: across the K2 modules, the Spearman rank correlation between
static closure size and runtime set size is >= 0.8.

## Method
Spearman rho with average ranks for ties, over the 153 successfully imported modules. 95% interval by
bootstrap over modules (5,000 resamples, seed 20261230, percentile). Kendall tau-b reported, not judged.
Top-decile overlap: share of the 15 modules with the largest runtime set that are also among the 15 with the
largest static closure (reported, not judged).

## Verdict
- PASS: bootstrap lower bound >= 0.8.
- FALSIFIED: bootstrap upper bound < 0.8.
- INCONCLUSIVE: otherwise.

Stopping rule: one computation; no tuning. Limits: stdlib only, import-time runtime set, one interpreter build.
