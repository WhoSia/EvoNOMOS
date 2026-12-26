# Current experiments

Each experiment keeps its question, frozen inputs, outputs and receipt together. Rules: [AGENTS.md](../../AGENTS.md).

| Item | Question | Standing |
| --- | --- | --- |
| [`pathlib_intervention/`](pathlib_intervention) | Do cold and warm path representations keep the same public behavior under concurrency? | CLOSED / SCOPED — diagnostic closed with the pathlib line |
| [`pathlib_intervention/incomplete_unc_history/`](pathlib_intervention/incomplete_unc_history) | Does a cached representation change results for incomplete UNC inputs? | CLOSED / SCOPED — counterexample (yes, on CPython 3.14.0); no further micro cases |
| [`pathlib_cache_repair/`](pathlib_cache_repair) | Can a guarded compressed raw-path cache keep the cache-free contract on small PurePath inputs? | CLOSED / SCOPED — guarded matches removal on 214,742 cases; UNC-like drives lose compression |
| [`pathlib_cache_repair/closeout/`](pathlib_cache_repair/closeout) | Does the guarded cache hold on CPython 3.14.0 test_pathlib literal inputs, and can complete UNC drives be re-admitted? | **CLOSED / SCOPED** — guarded 0 mismatches on test_pathlib literals and 214,742 sealed cases; complete-UNC relaxation rejected (124 mismatches); line closed |
| [`interface_coupling_signflip/`](interface_coupling_signflip) | Where do concrete coupling, a relay interface, DIP and over-abstraction flip the sign of change cost over provider-specific demand share r and client reuse k? | Exploratory synthetic contrast; dip beats concrete iff r > 1/(k+1) across 12,928 grid cells (k 1..32, m {1,2,3,5}, r 0.00..1.00); relay and over-abstraction dominated; MacCormack PC 0.333/0.37/0.19 reproduced; runtime measured (dip −14%, over +11%, relay +23%); C2 remains HYPOTHESIS |
| [`composition_root_signflip/`](composition_root_signflip) | Does the interface-coupling sign flip survive when every structure includes its composition root (wiring module)? | Exploratory synthetic boundary test — symmetric root leaves the threshold at r > 1/(k+1) (12,928 cells); registry root (no static provider import) r > 1/(k+2); asymmetric root-in-dip-only r > 2/(k+1); relay and over-abstraction dominated; C2 remains HYPOTHESIS |
| [`pathlib_prediction/`](pathlib_prediction) | Do temporal-split rankers predict files changed later? | **PARKED (instrumental inversion — changed-file leakage benchmark, not a structural intervention or sign-flip test)**. Resume only as a ranker inside a real C2 intervention cohort. |
| [`retrospective_cohort/`](retrospective_cohort) | What do simple rankers reach on fix commits? | **PARKED (instrumental inversion — changed-file leakage benchmark, not a structural intervention or sign-flip test)**. Resume only inside a real C2 intervention cohort. |
| [`retrospective_cohort/message_history/`](retrospective_cohort/message_history) | Without file names, does retrieval over past commit subjects beat frequency and path words? | **PARKED (instrumental inversion — changed-file leakage benchmark, not a structural intervention or sign-flip test)**. Resume only inside a real C2 intervention cohort. |
| [`audit08_results.json`](audit08_results.json) | Replays of earlier scripts | Retrospective receipts, not preseals |

Other files in this directory predate the one-folder-per-experiment rule. Do not move them without updating the receipt verifier.
