# Constructed interface intervention — research note

2026-12-31 (Q255). CONSTRUCTED_BENCHMARK pilot: a synthetic controlled intervention on generated executable Go fixtures; no claim-gate change (C2 HYPOTHESIS, C5 BLOCKED, LAW-R2 HOLD). Protocol `protocol.txt` (778ba21, revised 89219df before the harness existed; both commits precede any run). Harness + tests (30 commits, 5aa43dd; one file each, ≤100 lines). Result `result.json` (7d57f49), receipt `receipt.json`. Inbox unchecked (Notion inbox not read in this run).

## Why this experiment
DSP-078 (Python, 3/5 eligible) and its Go adaptation (2/5 eligible) both stopped at INSUFFICIENT_COHORT: real projects rarely insert a separate-module interface over an existing provider. The next step named in the DSP-078 note was a constructed intervention. This pilot pre-registers and executes it on synthetic fixtures, explicitly not field evidence.

## Arms and workload
- `concrete` baseline; `dip` interface insertion (contract.Service, providers implement implicitly, clients take the interface, main wires); `over` same as dip plus one adapter package per client; `placebo` a forwarding `Wrapper` type inside the provider package (no new package, no interface).
- Paired workload: same event list applied to concrete and the arm. `specific` (prob r) toggles provider i's prep helper arity; `contract` (prob 1-r) toggles the shared Compute arity; all edits are behaviour-preserving (callers pass literal 0).
- Metrics per event: `edit_files` (files whose rendered source changes), `ast_decls` (top-level declarations whose go/printer output changes, go/parser), `token_diff` (LCS token distance, go/scanner). Closure from go/parser imports.
- Grid k {1,2,4,8} × m {1,3} × r 0.0..1.0 step 0.1 = 88 cells per arm; R=40 replicates, T=100 events → 352,000 paired events; paired bootstrap over replicate means (B=2000, seed 20261231); "credited" = 95% CI upper bound < 0 on edit_files.

## Result — all 8 predictions held
- **Structure (P2)**: closure invariants matched in all 32 arm × (k,m) checks — concrete/placebo local k+2, global k+m+1; dip local 2, global k+m+2; over local 2, global 2k+m+2 (e.g. k=4,m=3: 6/8, 2/9, 2/13).
- **Edits (P3)**: every one of the 352,000 events matched the predicted edit count (specific: concrete/placebo k+1, dip/over 1; contract: concrete/placebo m+k, dip m+k+1, over m+2k+1); 0 mismatches.
- **Threshold (P4–P5)**: dip−concrete mean edit difference matches analytic 1−r(k+1) within 0.1237 in all 88 cells (tolerance 1.0); ast_decls difference equals edit_files difference on every event for dip and over. First negative mean r per (k,m): k=1 0.6/0.5, k=2 0.4/0.4, k=4 0.3/0.2, k=8 0.2/0.2 — all within one 0.1 grid step of 1/(k+1) for both m. First CI-credited r is identical (dip credited in 59/88 cells).
- **Over-fragmentation (P6)**: mean(over−dip) = (1−r)k within 0.11; 0 of 88 cells credited against dip; first negative r for over−concrete: k=1 0.7/0.7, k=2 0.6/0.7, k=4 0.6/0.6, k=8 0.6/0.6 — within 0.1 of (k+1)/(2k+1). Over beats concrete only at high r (36/88 cells credited) but never beats dip.
- **Placebo null / false positive (P7)**: paired edit difference exactly 0 on all 352,000 events; 0/88 cells credited on edit_files, ast_decls and token_diff (false-positive rate 0.00 on each metric). Decl/token costs are non-negative per event: the wrapper adds mirror code (k=4,m=3,r=0.5: decls 1.994, tokens 9.467 more than concrete) without reducing ripple. Intervention footprint at k=4,m=3: placebo 7 changed files vs dip 9, over 13 — footprint alone separates nothing.
- **Tokens (P8)**: specific-event mean token diff dip = over < concrete < placebo in all 80 cells with r > 0 (k=4,m=3: 8 = 8 < 16 < 20). Contract token differences were not predicted (concrete repeats m call sites per client, so dip is cheaper there in tokens too).
- **Behaviour (P1)**: 8/8 builds (`go run .`) at k=3,m=2, initial and after the fixed 6-event sequence, matched the expected output for every client, provider and x in −3..10.

## Verdict and next step
This is a constructed benchmark: it confirms that the pre-registered generator, metrics and decision rule reproduce the sign-flip threshold 1/(k+1) on actual edited Go source and do not credit a cosmetic wrapper. It does not replace the field natural experiment (both cohorts remain INSUFFICIENT_COHORT) and changes no gate: C2 HYPOTHESIS, C5 BLOCKED, LAW-R2 HOLD. Next (not sealed): a Python twin with the same generator/metrics for a cell-by-cell Go/Python comparison; and a real-provider constructed intervention (mechanical DIP refactor of one real provider, behaviour-equal under its own tests, replay of later edits).

## Tests run
- `go vet ./...` clean; `go test ./...` 21 tests OK (render, diff, closure, workload, bootstrap, analysis, go-run behaviour equivalence).

## Limits
Generated fixtures; render-template edits, not maintainer edits; static import closure only; symmetric root in every arm; no human adjudication; no field evidence; no C5 evidence; Go only.
