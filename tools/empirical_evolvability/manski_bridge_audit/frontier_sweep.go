package main

const frontierAssumption = "MTR(delta): at most fraction delta of the population violates Y(1) <= Y(0) (treatment not harmful, C2 direction); sharp identified set [L_none, min(delta, U_none)]; breakdown delta* = U_none = q11 + q00 = 1 - (q01 + q10)"

// CohortsOf rebuilds per-cohort count tables from the pooled Manski results.
func CohortsOf(per []CohortResult) []Cohort {
	cs := make([]Cohort, 0, len(per))
	for _, r := range per {
		cs = append(cs, Cohort{ID: r.ID, Repo: r.Repo, Lang: r.Lang, K: r.K,
			Counts: Counts{N: r.N, N11: r.N11, N01: r.N01, N1: r.N1}})
	}
	return cs
}

// ManskiFrontierOf sweeps the MTR(delta) violation budget over the cohorts.
func ManskiFrontierOf(cs []Cohort, deltas []float64) ManskiFrontier {
	res := ManskiFrontier{Assumption: frontierAssumption}
	var sumL, sumU float64
	for _, c := range cs {
		q11, q01, pT1 := c.Counts.probs()
		b := ExactBounds(q11, q01, pT1)
		res.Cohorts = append(res.Cohorts, CohortFrontier{ID: c.ID, Lower: b.L,
			UpperNone: b.U, BreakdownDelta: b.U, BreakdownExact: ExactBreakdown(c.Counts).RatString()})
		sumL += b.L
		sumU += b.U
		if b.U > res.PooledBreakdownDelta {
			res.PooledBreakdownDelta = b.U
		}
	}
	k := float64(len(cs))
	res.PooledLower, res.PooledUpperNone = sumL/k, sumU/k
	for _, d := range deltas {
		u := 0.0
		for _, cf := range res.Cohorts {
			u += MTRUpper(d, cf.UpperNone)
		}
		u /= k
		res.Sweep = append(res.Sweep, FrontierPoint{Delta: d, PooledUpper: u,
			PooledTighten: res.PooledUpperNone - u})
	}
	return res
}
