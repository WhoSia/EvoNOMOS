# Runtime import-closure sign-flip — research note

2026-12-29. Exploratory synthetic boundary/counterexample test; no claim-gate change (C2 HYPOTHESIS, C5 BLOCKED, LAW-R2 HOLD). Protocol: `protocol.txt` (f0c23a7c). Harness + tests: `run.py`, `test_run.py` (a1d1777b). Receipt: `receipt.json` (ce39505a). Inbox unchecked (Notion not accessed).

## Question
`composition_root_signflip` (df351fdf) reported that a registry composition root (`dip_registry_root`, whose app loads provider i by name via `importlib.import_module`) beats `concrete_root` iff r > 1/(k+2), against r > 1/(k+1) for `dip_root`, while noting that its `app -> p_i` import is invisible to the static AST graph. Does that r > 1/(k+2) codicil survive when the import graph counts runtime import dependencies observed during execution?

## Result — all seven pre-registered predictions PASS
- **P1** Static AST closure formulas of df351fdf replicated on all 128 (k, m) pairs (k 1..32, m ∈ {1,2,3,5}).
- **P2** For `concrete_root`, `relay_root`, `dip_root`, `over_root`, the runtime edge set equals the static edge set at every (k, m).
- **P3** For `dip_registry_root`, runtime adds exactly m edges `app -> p_i` (i = 0..m-1) and nothing else.
- **P4** Under the runtime graph, `dip_registry_root` closure moves from local 1 / global k+m+2 to **local 2 / global k+m+2**; the other four structures are unchanged. At k=6, m=3: concrete_root 8/10, relay_root 9/11, dip_root 2/11, dip_registry_root 1/11 → 2/11, over_root 2/17.
- **P5** Runtime `dip_registry_root` vs `concrete_root` first grid r is within 0.0101 of **1/(k+1)** for every (k, m), independent of m. (m=3: k=1 0.51 vs analytic 0.50, k=6 0.15 vs 0.1429, k=32 0.04 vs 0.0303.) The static r > 1/(k+2) codicil does not survive runtime dependency accounting.
- **P6** Under runtime closures `dip_registry_root` ties `dip_root` (E(r) identical) at all 12,928 (k, m, r) cells; `relay_root` never beats `concrete_root` and `over_root` never beats `dip_root` or runtime `dip_registry_root` (0 dominance cells each).
- **P7** Prior-harness audit: `interface_coupling_signflip.purge` (`OURNAME`) matches interface/p*/c*/a* but **not `app`**; `app` survives that purge and is reused as the same object after switching fixtures. With all fixture modules including `app` purged between loads, all five rooted structures still pass the reference behavior (294 checks at k=6,m=3; 28 at k=1,m=1 each), so df351fdf's behavioral claim is unaffected; only its dynamic `app` path and runtime O8 observations used a stale `app`.

## Verdict and next step
The registry-root threshold relaxation is an artifact of the static AST model ignoring the dynamic import edge. Counted at runtime, the registry root offers no sign-flip advantage over the direct DIP root on this cost proxy. The synthetic interface-coupling composition-root line gets its verdict and is closed; no further synthetic micro-case. Next: real-scale C2 structural intervention and sign-flip test.

## Tests run
- `python3 -m unittest -v test_run` → 5 tests OK.
- `python3 tools/audit/verify_empirical_receipts.py --self-test` → exit 0.
- Rerun of `composition_root_signflip/run.py`: predictions, formulas, thresholds, dominance and behavior identical to committed result.

## Limits
Synthetic generated fixtures; import/dependency closure is a propagation proxy, not observed maintainer edits or labor; runtime edges are the union seen while exercising each provider once; CPython 3.12 single machine; no C5 evidence.
