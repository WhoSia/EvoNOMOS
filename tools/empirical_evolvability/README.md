# Current experiments

Each experiment keeps its question, frozen inputs, outputs and receipt together. Rules: [AGENTS.md](../../AGENTS.md).

| Item | Question | Standing |
| --- | --- | --- |
| [`pathlib_intervention/`](pathlib_intervention) | Do cold and warm path representations keep the same public behavior under concurrency? | Scoped diagnostic |
| [`pathlib_intervention/incomplete_unc_history/`](pathlib_intervention/incomplete_unc_history) | Does a cached representation change results for incomplete UNC inputs? | Exploratory counterexample (yes, on CPython 3.14.0) |
| [`pathlib_cache_repair/`](pathlib_cache_repair) | Can a guarded compressed raw-path cache keep the cache-free contract on small PurePath inputs? | Exploratory; guarded matches the reference on 214,742 cases per variant; UNC-like drives lose compression |
| [`pathlib_prediction/`](pathlib_prediction) | Do temporal-split rankers predict files changed later? | **PARKED (instrumental inversion — changed-file leakage benchmark, not a structural intervention or sign-flip test)**. Resume only as a ranker inside a real C2 intervention cohort. |
| [`retrospective_cohort/`](retrospective_cohort) | What do simple rankers reach on fix commits? | **PARKED (instrumental inversion — changed-file leakage benchmark, not a structural intervention or sign-flip test)**. Resume only inside a real C2 intervention cohort. |
| [`retrospective_cohort/message_history/`](retrospective_cohort/message_history) | Without file names, does retrieval over past commit subjects beat frequency and path words? | **PARKED (instrumental inversion — changed-file leakage benchmark, not a structural intervention or sign-flip test)**. Resume only inside a real C2 intervention cohort. |
| [`audit08_results.json`](audit08_results.json) | Replays of earlier scripts | Retrospective receipts, not preseals |

Other files in this directory predate the one-folder-per-experiment rule. Do not move them without updating the receipt verifier.
