# EvoNOMOS agent rules

## Knowledge inbox

Shared by every AI working here (GPT and Claude). Chat memory does not carry over between sessions or providers; these pages do.

- Before substantive research: read the open list (「미처리 목록」) at the top of the Notion page "Research Telegram — Cross-Lab Knowledge Dispatch & Inbox". For each entry addressed to EvoNOMOS, read its source, record ACK, APPLIED (with an evidence link), DEFERRED or REJECTED (with a reason) under the telegram, and remove its line from the list.
- Before reading a paper: search "Research OS — Paper Study Library" for an existing note and extend it instead of starting a new one.
- When finishing: if a result, counterexample, correction or method would change another project's next step, append a telegram (`RT-YYYYMMDD-NNN`, following the rules on that page) and add its line to the open list. Otherwise send nothing.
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
