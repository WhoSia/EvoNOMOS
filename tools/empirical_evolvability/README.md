# Current experiments

Each experiment keeps its question, frozen inputs, outputs and receipt together. Rules: [AGENTS.md](../../AGENTS.md).

| Item | Question | Standing |
| --- | --- | --- |
| [`pathlib_intervention/`](pathlib_intervention) | Do cold and warm path representations keep the same public behavior under concurrency? | Scoped diagnostic |
| [`pathlib_intervention/incomplete_unc_history/`](pathlib_intervention/incomplete_unc_history) | Does a cached representation change results for incomplete UNC inputs? | Exploratory counterexample (yes, on CPython 3.14.0) |
| [`pathlib_prediction/`](pathlib_prediction) | Do temporal-split rankers predict files changed later? | 4 of 14 cases labeled; no ranking conclusion |
| [`retrospective_cohort/`](retrospective_cohort) | What do simple rankers reach on fix commits? | Exploratory; much of the word advantage comes from file names in subjects |
| [`audit08_results.json`](audit08_results.json) | Replays of earlier scripts | Retrospective receipts, not preseals |

Other files in this directory predate the one-folder-per-experiment rule. Do not move them without updating the receipt verifier.
