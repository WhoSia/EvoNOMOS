# HTTPX intervention protocol — DRAFT / EXPOSED
Base: encode/httpx eba29da632c3a0fce55a54fc18cd6b147db43726.
Candidate: httpx/dispatch/http11.py HTTP11Connection; client connection.py.
The later #616 diff and DSP-078 labels are already exposed. This is a development
case, not a blind holdout. Future independent cases require a new frozen protocol.
Baseline requirements: establish public contracts from dated docs and tests;
send, close, timeout, exceptions, HTTP/2 and TLS tunnel are candidate observations,
not verified guarantees. If old suite/dependencies cannot run, stop with HOLD.
Construct original and minimally interfaced arms from the same base. Freeze both
patches before selecting future demands. Run the same existing suite and boundary
cases; any contract violation means no cost comparison for that arm.
Select demands from issue text and acceptance criteria without reading future diffs:
provider-only changes preserve the common contract; contract changes alter it and
at least one consumer requirement. Classify unknown/mixed as excluded, with reasons.
This historical candidate is exposed, so classification is exploratory.
Use equal edit rights, evidence, tests, and fixed time budget for both arms. Record
initial intervention footprint H and per-demand paired changed files, tokens,
contract pass, failure, timeout and infeasibility. Do not interpret file counts as
human time. Measure human effort independently if claiming labor cost.
Model H+n[-ra+(1-r)b], with n fixed in advance; a and b are paired per-demand
cost differences, r is demand mix, H upfront intervention cost. Crossing is
(b+H/n)/(a+b) only when a+b>0; interior requires 0<r*<1. Dependence and
history effects invalidate simple additivity; report sequence and sensitivity.
Before independent test freeze n, demand sampling, measurement and stopping rules.
Stop at fixed n; missing oracle, invalid arm, unknown cost or no demands on both
sides gives INCONCLUSIVE. Falsify a frozen predicted sign if observed difference
has the opposite sign under both valid arms and prespecified cost definition.
Exposed exploratory results cannot promote C2/C5. Candidate fallback: requests or
werkzeug, conditional on unexposed suitable source, authoritative tests and rights.
