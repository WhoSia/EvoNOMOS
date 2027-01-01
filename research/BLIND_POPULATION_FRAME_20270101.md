# Blind population frame query receipt — 2027-01-01 (CAPPED, HOLD)
Criteria: research/BLIND_SELECTION_CRITERIA.md at 3e31a83ac46639e3; no rule changed.
Status: CAPPED FRAME, INCOMPLETE. Certified random sampling = HOLD under the
criteria's search-cap clause ("if search caps prevent complete enumeration,
HOLD rather than claim random sampling").
Generator: this same implementer agent (not an independent selector; no
blindness certified by this document).

## Queries (deterministic; GitHub search/repositories via gh api)
- q = `language:{LANG} stars:>=1000 archived:false fork:false`
- sort=stars, order=desc, per_page=100, page=1..10 (search cap 1000/query).
- 30 page requests, 2.4 s spacing; Python p8 HTTP 502 retried once at
  12:48:15Z-12:48:19Z (retry succeeded, 100 items).
- Window (UTC): Python 12:45:00-12:45:41 + retry; Rust 12:46:05-12:47:02;
  TypeScript 12:47:04-12:48:06. Page timestamps: frame/page_receipts.tsv.
- Every response: incomplete_results=false; items per page = 100 (10/10).

| Language | total_count | pages | retrieved | coverage | cap hit |
| --- | --- | --- | --- | --- | --- |
| Python | 11578 | 10 | 1000 | 8.6% | YES |
| Rust | 2632 | 10 | 1000 | 38.0% | YES |
| TypeScript | 6440 | 10 | 1000 | 15.5% | YES |

Total retrieved 3000; duplicate IDs across pages 0; fork=true 0;
archived=true 0; language mismatch 0; stars<1000 0.
Search API cannot sort by immutable repository numeric ID; local ordering by
ID is applied only after retrieval. Coverage is a truncated top-by-stars
subset, NOT a frame of the population.

## Missing metrics (null, not imputed)
first_parent_commits_through_cutoff (>=500), test_suite_at_baseline,
historical stars at cutoff 2025-12-31 (all star counts are discovery-time
2027-01-01 values), complete enumeration above the 1000/query cap.

## EXCLUDED_EXPOSED masking
Sources: 143 lower-cased github.com/owner/repo strings from git grep over
EvoNOMOS tracked files + BLIND_CANDIDATES_FROZEN_20270101 (encode/httpx,
pallets/itsdangerous, django/asgiref, encode/starlette) +
HTTPX_INTERVENTION_PREREG named fallbacks (psf/requests, pallets/werkzeug).
Masked records inside the retrieved subset (12): psf/requests, python/mypy,
pallets/click, pytest-dev/pytest, rust-lang/futures-rs, python/cpython,
encode/httpx, bevyengine/bevy, margelo/react-native-vision-camera,
langchain-ai/langgraph, tursodatabase/turso, pydantic/pydantic-ai.
Eligible records after fork/archived/language/stars/exposed filters: 2988
(Python 992 / Rust 997 / TypeScript 999).

## Frozen manifest digests and storage
- Full manifest JSON (3000 records + query receipts + flags):
  sha256 554a79899392deedb6f5abba77cb869de74947dd032c54893dc5270f659adb5f
- Canonical eligible list (2988 records, id-sorted, compact JSON):
  sha256 83d893e655811bca0a68b8730d1935ee4f62ce7dfcbda0ecc87e615e00649121,
  617123 bytes.
- Stored outside Git (too large for the <=100-line commit rule):
  work/q409_evonomos_httpx_frame_20270101/frame/blind_population_frame_20270101.json
  (+ raw page JSON, fetch_pages.sh, build_manifest.py in the same folder).

## Draw script (tools/draw_blind_sample.py)
- Seed default 20270101, k=3; sorts by numeric ID, Random(seed).shuffle,
  walks sequentially without replacement, skips exposed names and
  pre-recorded eligibility failures (--failed JSON), records every exclusion.
- Refuses manifest complete!=true: exit 2, status HOLD. Verifies canonical
  eligible hash (exit 3 on mismatch). --exploratory-incomplete is the only
  way past an incomplete frame and labels output
  EXPLORATORY_NON_CERTIFYING_INCOMPLETE_FRAME.
- Tests: tests/test_draw_blind_sample.py 4 tests pass (full tests/ 11 pass).
- Observed on this frame: default -> exit 2 HOLD; exploratory -> exit 0,
  drawn TimelyDataflow/differential-dataflow (35096584), pyinstaller/pyinstaller
  (2835111), artilleryio/artillery (36437041), exclusions []. This exploratory
  output is a pipeline exercise only, not a blind selection.

## HOLD and next step (independent selector)
To leave HOLD, an independent selector needs complete enumeration not capped
at 1000 per query, e.g. star-band partitioning with overlap and ID dedupe,
or a bulk ID list from GH Archive/BigQuery, then numeric-ID sort, dated
manifest, and SHA-256. Only then rerun seed 20270101 and record per-repo
eligibility (500 first-parent commits through 2025-12-31, baseline test
suite) with reasons. No outcome, star or commit count is invented here.
