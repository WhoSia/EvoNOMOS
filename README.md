# EvoNOMOS

**Evolutionary Nomology, Optimization, and Measurement of Software Organization**

A laboratory for finding *conditional* laws of software design: which structure wins, fails or reverses, under which requirements, edit permissions and later changes. SOLID is one rival family of conditional hypotheses, not an axiom. Outcomes (correctness, change cost, runtime, testability, failures) are not forced into one score.

## Where things stand

Authoritative gate data: [`tools/adr_pilot/claim_gates.json`](tools/adr_pilot/claim_gates.json). Snapshot of 2026-12-25:

| Claim or program | Status |
| --- | --- |
| C1, C3, C4 | SCOPED |
| C2 | HYPOTHESIS |
| C5 | BLOCKED |
| LAW-R1-P44 | RUNNING |
| LAW-R2, S3 | HOLD |

No new general law, causal labor effect or independent predictive advantage is claimed.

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
