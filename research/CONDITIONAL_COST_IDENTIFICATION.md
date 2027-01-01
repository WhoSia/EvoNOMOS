# Conditional interface cost: estimand and failure boundary
Status: model specification; no estimated field threshold or causal effect.
Let D_j=C_interface,j-C_concrete,j on paired feasible repairs to the same
requirement, with equal rights and contracts. H is intervention creation cost
on the same scale; include review and tests only if actually measured in both.
For independent stationary demand categories S and K, let
a=-E[D|S], b=E[D|K], r=P(S), P(K)=1-r. Then
E[Delta_n]=H+n[-ra+(1-r)b]. r is the share of S demands, NOT the
fraction of downstream files changing. a and b need not be positive.
Proxies: r = eligible S count / adjudicated S+K count, excluding unknowns
only with disclosure; a,b = paired differences in edited files OR tokens
OR timed person-minutes. These distinct units must never be summed.
H = initial paired differential in the SAME unit; no proxy implies human effort.
A measured change is not proof it was necessary: independent alternatives remain.
Set g=ra-(1-r)b. If H>0 and g>0, n*=H/g and expected delta
is negative only for integer n>n*. If g<=0 and H>0, the additive expected
model never breaks even; H=0, g=0 is a tie, not a loss.
At g near zero, n* is unstable. Report confidence/sensitivity region for the
joint (H,r,a,b), including dependence and clustering by repository/episode;
do not invert a confidence interval that crosses zero as if it were bounded.
Bounded alternatives: (r,a,b,H) region -> g range; g range crossing zero
means both no break-even and potentially very large finite n remain possible.
Selection/censoring, test coverage, effort proxies and estimates after observing
results can reverse interpretation. r varies with time, feedback and workload.
For nonstationary or interacting events use H+sum_j D_j with explicit sequence;
for unreachable valid repair use feasibility status, not an arbitrary numeric cost.
R90 separates path feasibility; R91 coordination costs do not determine file
boundaries; R86 requires same information and independently defined oracle.
R83 derived Chi sources cannot establish general costs or upstream equivalence.
All quantities presently unspecified; generated fixture crossing is not field data.
