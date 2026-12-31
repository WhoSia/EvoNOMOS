# Interface insertion co-change — Go adaptation note

2026-12-31 (Q239). Natural-experiment adaptation of `interface_insertion_cochange` (DSP-078, Python) to Go histories; no claim-gate change (C2 HYPOTHESIS, C5 BLOCKED, LAW-R2 HOLD). Protocol `protocol.txt` (1c48638, sealed before the run). Harness + tests f649bfb..58114ec (17 commits, one file each: go.mod, 13 source files, 3 test files). Result `result.json`, receipt `receipt.json`. Inbox unchecked (Notion inbox not read in this run).

## Result — INSUFFICIENT_COHORT
- Seven Go subjects (chi, cobra, echo, gin, testify, viper, zerolog), full first-parent non-merge history, 6,054 commits, 6.6 s (Go 1.23.4).
- Interface insertions found: 3 in 3 projects — echo `37f05202` (root package satisfies `engine.Cookie`; k=3), testify `4b2f4d2b` (`assert.CollectT` satisfies `require.TestingT`; k=3), zerolog `ea1184be` (`internal/cbor.Encoder` satisfies root `encoder`; k=1). chi, cobra, gin, viper: 0.
- Eligible (>= 3 specific events in both 40-commit windows): 2 (< 5) — echo (20 before / 21 after specific events) and testify (31 / 16). zerolog is ineligible (1 before specific). By the sealed stopping rule H1 and H2 are INSUFFICIENT_COHORT and no pooled number is interpreted. Per-intervention rates are in `result.json` only.

## Verdict and next step
- Python (DSP-078): 6 insertions in 7 projects (all httpx, 2 commits), 3 eligible. Go (this run): 3 insertions in 7 projects, 2 eligible. Both stop below the sealed minimum of 5 eligible interventions. Pooled across both languages: 10 insertions in 13 projects and 12,920 first-parent commits, 6 eligible — still below the minimum and heterogeneous (two languages), so no pooled interpretation.
- The natural-experiment design has not reached the cohort minimum on libraries of this size in either language. The candidate next design named in the DSP-078 note stands unsealed: a constructed intervention (mechanical DIP refactor of one real provider, behavior-equal under its own test suite, then replay of later history).
- Post-hoc observation (exploratory, not a verdict): in Go a new satisfaction often appears as a provider type gaining methods that happen to match an interface declared elsewhere (testify CollectT, zerolog Encoder), not only as an interface inserted between an existing provider and its clients. That is a limit of the syntactic satisfaction definition, not evidence for C2.

## Tests run
- `go test ./...` → 3 tests OK (declaration shapes, shape keys, detection and windows on a synthetic Go history).
- `go vet ./...` clean.

## Limits
As declared in the protocol: syntactic method-set matching (no type checking or import-alias normalisation), pointer/value receivers merged, embedded and generic interfaces skipped, exported type declarations compared by kind only, test files excluded, `--no-merges` hides merge-carried changes, observational (projects chose when to satisfy interfaces), a client-side interface declaration counts even when P itself did not change, Go only.
