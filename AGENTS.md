# EvoNOMOS agent rules

## Knowledge inbox

Shared by every AI working here (GPT and Claude). Chat memory does not carry over between sessions or providers; these pages do.

- Before substantive research: read the open list (「미처리 목록」) at the top of the Notion page "Research Telegram — Cross-Lab Knowledge Dispatch & Inbox". For each entry addressed to EvoNOMOS, read its source, record ACK, APPLIED (with an evidence link), DEFERRED or REJECTED (with a reason) under the telegram, and remove its line from the list. Also read this project's rows in the Paper Study Notes view 「연결 대기」 (view-mode query), judge each, record a one-line judgment in its 「연결 메모」 (if it changes the next step, apply it and add this project to 「관련 연구」), then remove this project's name from 「연결 대기」.
- Before reading a paper: search "Research OS — Paper Study Library" for an existing note and extend it instead of starting a new one.
- When finishing: if a result, counterexample, correction or method would change another project's next step, append a telegram (`RT-YYYYMMDD-NNN`, following the rules on that page) and add its line to the open list. Otherwise send no telegram: if a study note or result touches another project without changing its next step, set 「연결 대기」 to that project on the study note with a one-line 「연결 메모」. Never leave a cross-project link only in a chat report.
- Without Notion access, write "Inbox unchecked" in the report.

## Research entry and evolutionary loop

- Start substantive sessions at the [Research OS Runtime Bootstrap](https://app.notion.com/p/3eaef561cf928120b0a6d2f0598f9b14), then the [EvoNOMOS current entry](https://app.notion.com/p/3caef561cf928153ae09eed2bf4b7d72), exact main revision and relevant evidence. The [Founding Constitution](https://app.notion.com/p/3cbef561cf928127a917c84bc0056546) and Origin & Drift Audit preserve the question, not an immutable method. Do not re-read every archived conversation when these sources suffice.
- Preserve both founding aims: challenge inherited principles such as SOLID and discover competing conditional structural laws. Search across structure choice, transition and retention (including simpler/non-OO structures). Keep real requirements, equivalent competing implementations, old client contracts, authorized edits, outcome vectors, falsifiers and scope; never optimize a proxy into a universal maxim.
- Generate competing hypotheses, test a discriminating intervention with independent demand when available, retain negative results and classical ties, then revise priorities (0–1 judgments, not measured probabilities). Prefer new real-world evidence over repeating an exhausted synthetic sweep. Do not number routine research loops or invent a Court for routine progress. Follow [repository policy](REPOSITORY_POLICY.md) and existing claim gates.
- Use the shared [Paper Study Library](https://app.notion.com/p/42eef561cf928185a465f396bb365054) before new notes, and update only the [single missing-literature Google Doc](https://docs.google.com/document/d/163NnGfwurMuP8ihqBphrns2v3fWYw956yCLgPoDYGwY/edit) with a required revision and readback. Old TXT and repo lists are retired.
- GPT and Claude use the [existing joint discussion](https://app.notion.com/p/425ef561cf9281e6ba0fc643244a54ec) for independently sourced claims, strongest rival, counterexample, and proposed next test; append rather than overwrite. No response or replication may be attributed to the other model before observed. Persist verified small deltas, refresh the current entry if the next action changes; Notion is narrative authority, Git executable authority.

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
