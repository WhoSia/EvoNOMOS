# Consistency audit — conditional interface costs
Basis: repository main e8b7a297, document-level comparison, not full prior-art audit.

| Source | Existing scope | Delta_n correspondence and required distinction |
| --- | --- | --- |
| R83 evidence and draft | Chi upstream vs research variants, independent oracle missing | No claim that Chi variants are original upstream; provenance is an appendix. |
| R86 | ADR forecast plus candidate B paired feasible repairs | Paired repair protocol reuses B; rationale-prediction endpoint remains distinct and ATLAS benefit unproved. |
| R90 | Contract-constrained paths; finite costs and option value | Delta_n is a stationary additive expectation, not a shortest-path theorem or proof of minimum cost. |
| R91 | Joint interface optimum H and coordination gap G | R91 H is total coordinated optimum; Delta_n H is upfront intervention differential. Rename in papers H_coord and H_init. |
| Cost identification | D=interface minus concrete; r=S share; a=-E[D|S], b=E[D|K] | a and b may be negative; r is not file propagation rate. Units must match. |

The symbols r also appear in R90 for interaction order and in other reports for
change rates: use r_mix for S share, r_order for interaction order. Requirement
frequency is not the fraction of dependent files modified. b is observed K-category
paired cost difference, not automatically a measured cognitive overhead.
Initial H can be a signed arm difference; earlier protocol's positive-cost model
requires H_init>=0 as an additional assumption. Nonadditive, infeasible, censored,
and missing costs cannot be inserted into the formula as zero or infinity.
Cai/Sullivan already study design constraints and option value; generic novelty is
not established. Classical baselines and independent behavior checks remain required.
Verdict: no logical contradiction under stated assumptions; naming collisions and
the H_init sign restriction require explicit treatment. Audit does not certify every
historical file or the empirical correctness of any reported results.
