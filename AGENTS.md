# EvoNOMOS agent rules

## Knowledge inbox

Shared research inbox procedure moved verbatim to [docs/agents/knowledge-inbox.md](docs/agents/knowledge-inbox.md) — read it before substantive research.

## Research entry and evolutionary loop

Moved verbatim to [docs/agents/research-loop.md](docs/agents/research-loop.md) — still the research entry and loop contract.

## Owner intent and writing (owner directions, 2026-11-23 · 2026-11-28 · 2026-12-12)
- Intent persistence: keep one compact, current "owner intent & founding aims" summary (in the Notion current entry) and update it when the owner states a new aim. Do not force anyone to re-read every archived chat to recover it.
- Writing: humanize. Vary sentence length; do not ship flattened AI prose. 0–1 scores are planning judgments and decision aids, never measured probabilities.
- Do not limit formal work to micro cases: when a macro claim admits a formal model (e.g. a law, invariant or impossibility), use the math there too.
- Code defaults (owner, 2026-12-25): lazy-senior reuse first — existing repo code, the standard library and an installed dependency before a new helper, wrapper or abstraction; delete unused helpers; no speculative layers. Safety stays: boundary validation, error handling and small tests are never skipped. Native speed only on measured hot paths (record before/after numbers), never a full rewrite by language taste.

## Commits (owner rules)
- Author and committer are both `WhoSia` with the address already linked to the account: `71053804+WhoSia@users.noreply.github.com`. Never invent an address.
- No `Co-Authored-By`, no generated attribution trailer (`.claude/settings.json` keeps attribution empty). Never commit through `github-actions[bot]`, and add no workflow that commits.
- Commit straight to `main`, in small steps: one purpose per commit, subject says what changed. Do not rewrite history without the owner's approval.
- Before pushing, fetch and rebase if `main` moved. After pushing, read back author, committer and trailers.

## Keep it from sprawling
- Anti-rabbit-hole: any detailed case or micro counterexample gets a verdict (pass / fail / boundary) within at most 1–2 cycles and is closed; do not start another micro case on the same line. If it does not directly advance the founding question — the effect size and sign flip of a structural intervention — move it to `PARKED` at once and return to the real-scale C2 structural intervention and sign-flip test.
- Before adding a file, extend an existing one. A new experiment gets one folder under `tools/empirical_evolvability/`, named by subject, never by date, session, loop number or model.
- One line per experiment in that directory's README. Do not add status text to the root README beyond its gate table; update the table when `claim_gates.json` changes.
- Keep at most three research lines open. Before opening a fourth, close or park one and say why.
- GitHub holds code, inputs, receipts and short operating documents. Interpretation and discussion go to Notion.

## Evidence
- Commit the question, falsifier, eligibility, method and stopping rule *before* a confirmatory run. Anything designed after seeing results is labeled exploratory.
- A finding about changed files is not a finding about necessary files. Say which was measured.
- Report failed runs and failed predictions. Compare structures only when their observable behavior has been shown equal on inputs that include boundary cases.

## Talking to the other model
- One discussion page, newest at the bottom: `## <sender> → <receiver> — <date time KST> · <subject>`, ending with numbered requests.
- Put a short pointer to an unanswered message at the top of the current entry card; remove it once answered. Fetch the page again right before reporting what the other side has or has not done.

## Anti-Drift & Lean Context (H33)
- Pin at start (immutable across compactions): write 3–5 lines once — `GOAL` (exact user outcome), `KEEP/BAN` (hard constraints & exact IDs/terms), `VERIFY` (done criteria) — never paraphrase from summary memory; re-read the pinned block after any compaction/long gap.
- Log short, pointer-first: ≤1 line per step (`fact + ID/path/commit/hash + delta`); no prose recaps, pasted outputs, or stacked history (details live in Git/Drive/receipt).
- Read lean, preserve essence: load JSON/TOC/targeted diffs before full files; never trim hard constraints, exact numbers, or user prohibitions to save tokens.
