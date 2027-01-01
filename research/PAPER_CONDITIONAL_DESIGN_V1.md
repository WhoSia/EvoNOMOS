# Conditional Interface Design — Paper V1 Outline
Status: research outline; no general empirical law or verified field threshold.

## 1. Problem
When does introducing an interface lower or raise contract-preserving change cost?
Compare valid implementations under equal rights, requirements and information;
separate code behavior, machine work, file metrics and measured human effort.

## 2. Model and failure conditions
For D=interface cost minus concrete cost, H_init upfront, r_mix=P(S),
a=-E[D|S], b=E[D|K], E[Delta_n]=H_init+n[-r_mix*a+(1-r_mix)*b].
If H_init>0 and g=r_mix*a-(1-r_mix)*b>0, n*=H_init/g; strictly lower
cost requires integer n>n*. If g<=0 no break-even under these assumptions.
At H_init=0 and g=0 there is a tie. Costs must share units, unknowns are not zero,
and nonstationary or interactive events require sequence-level costs. An interval
for g crossing zero does not support a finite upper bound for n*.

## 3. Existing evidence
Q239 raw records: Python 6/3 eligible and Go 3/2 eligible; totals 9/5 rows,
not independent project replicates. Both sealed cohorts INSUFFICIENT_COHORT.
Constructed intervention used generated source; its threshold is model-specific.
Actual H, a, b, r_mix, human costs, threshold: [TBD — UNMEASURED].
Cai/Sullivan 2012 model design dependencies and option value; Geipel/Schweitzer
2012 show dependence does not reliably imply co-change. No novelty asserted.

## 4. R83–R91 compatibility
R83 is a provenance appendix; R86 candidate B supplies matched feasible repairs;
R90 supplies contract-constrained path costs, not empirical superiority; R91's
H_coord is a joint optimum, distinct from H_init. Costs are not source boundaries.

## 5. Design
HTTPX base eba29da632c3a0fce55a54fc18cd6b147db43726 is EXPOSED development,
not holdout. Contract and full test execution [TBD — UNMEASURED]. Blind criteria
are frozen, but cohort is HOLD until complete sampling frame and independent selector
exist. Freeze demands and oracle before inspecting future outcome; use equal evidence,
matched old/new tests, time and editing rights. Record failures and infeasibility.

## 6. Kill list and threats
PARK independent ATLAS advantage pending equal-information ADR comparison; KILL
static dependency closure as a sufficient necessary-edit oracle; PARK synthetic
language twins. Threats: prior exposure, selection, oracle bias, nonstationarity,
cluster dependence, unobserved repair alternatives and proxy-to-human-cost leap.
Claims C2 HYPOTHESIS, C5 BLOCKED, LAW-R2 HOLD; no promotion by this outline.

## 7. Non-blind pilot addendum (2027-01-01, EXPOSED)
HTTPX base eba29da (non-blind development, not holdout): collection 459 tests
exit 0; full suite HOLD in the sandbox (localhost resolution blocks HTTPS
fixtures; shim run 452 passed / 7 failed under Python 3.12 and 2027 test tools).
delta_n_estimator on real httpx history: #616 initial footprint 4 files / 99
lines; 8 of 11 follow-up commits measured, 3 fail closed on renamed paths;
single-repo data refused (at least two independent clusters required).
Paired counterfactual arm, r_mix, human effort and n* remain UNMEASURED.
Blind frame query receipt is capped at 1000/language by the search API: HOLD.
Details: research/HTTPX_PILOT_MEASUREMENT_20270101.md and
research/BLIND_POPULATION_FRAME_20270101.md. All [TBD — UNMEASURED] entries in
sections 3 and 5 stay unfilled; no blind result is reported here.
