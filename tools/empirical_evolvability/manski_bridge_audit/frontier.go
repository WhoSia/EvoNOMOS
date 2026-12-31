package main

import (
	"math"
	"math/big"
)

// FrontierPoint is one relaxation step of the MTR(delta) sensitivity sweep.
type FrontierPoint struct {
	Delta         float64 `json:"delta"`
	PooledUpper   float64 `json:"pooled_upper"`
	PooledTighten float64 `json:"pooled_tightening"`
}

// CohortFrontier is one cohort's MTR(delta) breakdown point. Under MTR(delta)
// at most a fraction delta of units violate Y(1) <= Y(0) (the C2 direction,
// treatment not harmful); the sharp identified set is [Lower, min(delta,
// UpperNone)] and BreakdownDelta = UpperNone = q11 + q00 is the smallest delta
// at which the upper bound regains the no-assumption U.
type CohortFrontier struct {
	ID             string  `json:"id"`
	Lower          float64 `json:"lower"`
	UpperNone      float64 `json:"upper_none"`
	BreakdownDelta float64 `json:"breakdown_delta"`
	BreakdownExact string  `json:"breakdown_exact"`
}

// ManskiFrontier is the Manski-bound sensitivity to the violation budget
// delta: pooled upper(delta) is the mean over cohorts of min(delta, U_i).
type ManskiFrontier struct {
	Assumption           string           `json:"assumption"`
	PooledLower          float64          `json:"pooled_lower"`
	PooledUpperNone      float64          `json:"pooled_upper_none"`
	PooledBreakdownDelta float64          `json:"pooled_breakdown_delta"`
	Cohorts              []CohortFrontier `json:"cohorts"`
	Sweep                []FrontierPoint  `json:"sweep"`
}

// MTRUpper is the sharp MTR(delta) upper bound min(delta, upperNone) clipped
// to delta >= 0; it never exceeds the no-assumption upper bound.
func MTRUpper(delta, upperNone float64) float64 {
	return math.Min(math.Max(delta, 0), upperNone)
}

// ExactBreakdown is the exact breakdown rational U_none = (n11 + n00) / n.
func ExactBreakdown(c Counts) *big.Rat {
	n10 := int64(c.N1 - c.N11)
	n00 := int64(c.N) - int64(c.N11) - int64(c.N01) - n10
	return big.NewRat(int64(c.N11)+n00, int64(c.N))
}
