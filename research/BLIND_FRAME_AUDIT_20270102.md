# Blind frame and draw audit — 2027-01-02 (offline; frame unchanged; HOLD stands)
Criteria: research/BLIND_SELECTION_CRITERIA.md at 3e31a83ac46639e3; no rule changed.
Frame audited: blind_population_frame_20270101.json (stored outside Git), seed 20270101, k=3.
Status: CAPPED FRAME, INCOMPLETE; no certified draw exists; random sampling stays HOLD.
This audit adds measurements only — no cohort, no eligibility call, no outcome seen.

## 1. Independent re-verification of the frozen frame (recomputed 2027-01-02)
Tool: tools/audit_blind_frame.py (new; reads the manifest only), Python 3.12.16.
- Manifest file sha256 554a79899392deedb6f5abba77cb869de74947dd032c54893dc5270f659adb5f matches
  the 2027-01-01 receipt (full manifest, 3000 records).
- Canonical eligible list: 2988 records, 617,123 bytes, sha256
  83d893e655811bca0a68b8730d1935ee4f62ce7dfcbda0ecc87e615e00649121 — both equal the receipt
  and the manifest's own claims; the eligible_records count claim matches the list length.
- Unique ids 2988, unique lower-cased full_name 2988, ids ascending; the 12 exposed_masked
  names are absent from eligible; per language Python 992 / Rust 997 / TypeScript 999.
- 3000 retrieved records: fork 0, archived 0, stars<1000 0, language field equals the query
  language; raw_flags empty.
- Every integrity invariant PASS (audit exit 0).

## 2. Sampling-frame bias (measured; the frame is not a probability sample)
| Language | total_count | retrieved | frame | coverage | pop. share | frame share | enrichment | star floor |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Python | 11578 | 1000 | 992 | 8.64% | 56.07% | 33.20% | 0.592 | 10,477 |
| Rust | 2632 | 1000 | 997 | 37.99% | 12.75% | 33.37% | 2.618 | 3,016 |
| TypeScript | 6440 | 1000 | 999 | 15.53% | 31.19% | 33.43% | 1.072 | 8,790 |

- Coverage ratio max/min = 4.40. Every Python repository below 10,477 stars is outside the
  frame while a Rust repository at 3,016 stars is inside it: inclusion at equal stars depends
  on language. Pop. share = total_count over 20,650; enrichment = frame share / pop. share.
- The frozen rule draws uniformly over the frame without stratifying by language (k=3):
  expected counts 0.996 / 1.001 / 1.003 per language; P(all 3 same language) = 0.1109;
  P(no Python) = 0.2979; P(3 Python) = 0.0365. That mix is an artefact of the 1000-per-query
  cap, not of the population.
- Consequence: HOLD is reinforced. A complete next frame needs equal-coverage star bands (or a
  bulk ID list), and a draw over a language-stratified frame must state whether it stratifies.

## 3. Draw reproducibility
tools/draw_blind_sample.py on the frozen manifest after this wave's fixes:
- default -> exit 2 HOLD (unchanged).
- --exploratory-incomplete -> exit 0; JSON identical to the 2027-01-01 output: drawn
  35096584 TimelyDataflow/differential-dataflow, 2835111 pyinstaller/pyinstaller, 36437041
  artilleryio/artillery; exclusions []. A repeated run is identical.
This is still a pipeline exercise, not a blind selection.

## 4. Draw defects found and fixed (3 new tests fail on 32c872a, pass now)
| Trigger | Before | Now |
| --- | --- | --- |
| complete=true, no eligible_canonical_sha256 | DRAWN, CERTIFIED_FRAME_SEEDED_DRAW, frame_sha256 null | ERROR exit 3 (12f3e06) |
| k = 0 or k < 0 | DRAWN with drawn [] | ERROR exit 6 (47b2caa) |
| same id twice, or full_name in two letter cases | one repository drawn twice, still claimed without replacement | ERROR exit 5 (47b2caa) |
| tied ids | shuffle order depended on manifest order | closed by the unique-id requirement |

Tests: tests/test_draw_blind_sample.py +3 (0c616d3); tests/test_audit_blind_frame.py 4 (48fce00);
full tests/ 18 pass.

## 5. Limits
- No network call, no new frame, no cohort; 500 first-parent commits and baseline test suite
  were not measured.
- The audit checks the stored manifest against its own claims; it cannot show the API responses
  were honest or complete (the cap is itself the reason for HOLD).
- Reproducibility was run on Python 3.12.16 only; random.Random(seed).shuffle stability across
  interpreter versions is assumed from the documented random() guarantee, not tested here.
- The draw rule was not changed: no stratification was added; the bias is reported, not fixed.

Reproduce: python3 tools/audit_blind_frame.py <manifest>; python3 tools/draw_blind_sample.py
<manifest> --exploratory-incomplete; PYTHONPATH=. python3 -m unittest discover -s tests -p 'test_*.py'
