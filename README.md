# EvoNOMOS

**Evolutionary Nomology, Optimization, and Measurement of Software Organization**

A laboratory for finding *conditional* laws of software design: which structure wins, fails or reverses, under which requirements, edit permissions and later changes. SOLID is one rival family of conditional hypotheses, not an axiom. Outcomes (correctness, change cost, runtime, testability, failures) are not forced into one score.

## Where things stand

Authoritative gate data: [`tools/adr_pilot/claim_gates.json`](tools/adr_pilot/claim_gates.json). Snapshot of 2027-01-02:

| Claim or program | Status |
| --- | --- |
| C1, C3, C4 | SCOPED |
| C2 | HYPOTHESIS |
| C5 | BLOCKED |
| LAW-R1-P44 | RUNNING |
| LAW-R2, S3 | HOLD |

No new general law, causal labor effect or independent predictive advantage is claimed.

**Latest (2026-12-31 → 2027-01-02):**

- **Manski bridge audit** (2026-12-31, read-only): BRIDGE_GAP — the field cohort stays `INSUFFICIENT_COHORT` and no gate moves ([audit](docs/MANSKI_BRIDGE_AUDIT_20261231.md)).
- **Blind selection protocol and frame** (2027-01-01): criteria and blinded population frame; the GitHub search cap (1000 per language) left coverage at Python 8.6% · Rust 38.0% · TypeScript 15.5% of the 3000 retrieved records (2988 eligible), so the frame is CAPPED and certified random sampling is **HOLD** ([criteria](research/BLIND_SELECTION_CRITERIA.md), [frame](research/BLIND_POPULATION_FRAME_20270101.md)).
- **Blind frame audit and draw fixes** (2027-01-02, Q448b): independent re-verification — every integrity invariant PASS; `draw_blind_sample.py` now refuses a draw without a pinned frame hash and rejects non-positive k and duplicate repository identities ([audit](research/BLIND_FRAME_AUDIT_20270102.md)).
- **HTTPX pilot** (2027-01-01, exposed development case — not a holdout): baseline identity and collection PASS (459 tests collected); the suite is HOLD under Python 3.12 + 2027 test tools (localhost shim run: 452 passed, 7 failed), and `delta_n_estimator` measured H_init = 4 files / 99 lines on the exposed #616 candidate ([measurement](research/HTTPX_PILOT_MEASUREMENT_20270101.md), [prereg](research/HTTPX_INTERVENTION_PREREG.md)).

## Run something

Python 3.10+, standard library only:

```bash
python lawkit/reference/repair_frontier.py lawkit/fixtures/repair_frontier_example.json feature
```

It computes the cheapest contract-preserving repair under declared edit permissions, in a finite model you supply. It is not a source analyzer or a SOLID score. Details: [LawKit](lawkit/README.md).

## Map

| Path | Holds |
| --- | --- |
| `lawkit/`, `crates/` | Reusable solver, protocols, fixtures |
| `tools/empirical_evolvability/` | Current experiments with preseals and receipts ([index](tools/empirical_evolvability/README.md)) |
| `tools/audit/` | Receipt verifier |
| `tools/adr_pilot/` | Claim gates and decision pilot |
| `formal/` | Formal checks |
| `tools/`, `research/`, `papers/`, `active/` | Older experiments and notes; dated, not current status |

## Read before working

- [AGENTS.md](AGENTS.md): rules for every AI and human working here
- [Repository policy](REPOSITORY_POLICY.md): what belongs in GitHub, Notion and Drive
- [Current entry card](https://app.notion.com/p/3caef561cf928153ae09eed2bf4b7d72) and [GPT × Claude discussion](https://app.notion.com/p/425ef561cf9281e6ba0fc643244a54ec) (Notion)

## History

The long research chronology that used to fill this page is kept unchanged in [README at 138eb7c9](https://github.com/WhoSia/EvoNOMOS/blob/138eb7c90e02c80b975309fa19fdb866ae4a7760/README.md). Its "CURRENT" labels describe their own dates.
