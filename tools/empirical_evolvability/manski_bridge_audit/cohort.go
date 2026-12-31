package main

// Cohort is one eligible field intervention reduced to its binary 2x2 table.
type Cohort struct {
	ID     string `json:"id"`
	Repo   string `json:"repo"`
	Lang   string `json:"lang"`
	K      int    `json:"k"`
	Counts Counts `json:"counts"`
}

// CohortResult carries one cohort's point and conservative Manski bounds.
type CohortResult struct {
	ID           string  `json:"id"`
	Repo         string  `json:"repo"`
	Lang         string  `json:"lang"`
	K            int     `json:"k"`
	N            int     `json:"n"`
	N11          int     `json:"n11"`
	N01          int     `json:"n01"`
	N1           int     `json:"n1"`
	Q11          float64 `json:"q11"`
	Q01          float64 `json:"q01"`
	PT1          float64 `json:"pT1"`
	PlugInATE    float64 `json:"plug_in_ate"`
	Point        Bounds  `json:"point"`
	Conservative Bounds  `json:"conservative"`
	PointHasZero bool    `json:"point_contains_zero"`
}

// PooledManski averages the per-cohort Manski intervals (mean L, mean U) and
// builds the finite-sample outer interval: each estimated proportion in each
// cohort gets a two-sided Clopper-Pearson level alpha/(3k), a Bonferroni union
// bound over 3 proportions and k cohorts, so the mean outer interval covers
// the mean ATE with probability at least 1-alpha.
func PooledManski(cs []Cohort, alpha float64) (Bounds, Bounds, []CohortResult) {
	k := float64(len(cs))
	var lp, up, lc, uc float64
	per := make([]CohortResult, 0, len(cs))
	for _, c := range cs {
		q11, q01, pT1 := c.Counts.probs()
		pt := ExactBounds(q11, q01, pT1)
		cb := ConservativeBounds(c.Counts.N, c.Counts.N11, c.Counts.N01, c.Counts.N1, alpha/k)
		plug := 0.0
		if pT1 > 0 && pT1 < 1 {
			plug = q11/pT1 - q01/(1-pT1)
		}
		per = append(per, CohortResult{
			ID: c.ID, Repo: c.Repo, Lang: c.Lang, K: c.K,
			N: c.Counts.N, N11: c.Counts.N11, N01: c.Counts.N01, N1: c.Counts.N1,
			Q11: q11, Q01: q01, PT1: pT1, PlugInATE: plug,
			Point: pt, Conservative: cb, PointHasZero: pt.Contains(0),
		})
		lp += pt.L
		up += pt.U
		lc += cb.L
		uc += cb.U
	}
	return Bounds{L: lp / k, U: up / k}, Bounds{L: lc / k, U: uc / k}, per
}
