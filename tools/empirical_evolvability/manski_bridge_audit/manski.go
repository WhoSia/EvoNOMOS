package main

// Bounds is a closed interval [L, U] for an average treatment effect.
type Bounds struct {
	L float64 `json:"L"`
	U float64 `json:"U"`
}

// ExactBounds returns the sharp no-assumption Manski (1990) bounds for the ATE
// of a binary treatment T on a binary outcome Y, with JOINT probabilities
// q11 = P(T=1,Y=1), q01 = P(T=0,Y=1), pT1 = P(T=1):
//
//	L = q11 - q01 - P(T=1)
//	U = q11 + P(T=0) - q01
//
// Algebraically U - L = P(T=0) + P(T=1) = 1. With conditional risks
// P(Y=1|T=t) in place of q, L is not a lower bound; q_10 = P(T=1,Y=0) in
// place of q_01 keeps width 1 but misses the true ATE. Both negative controls
// live in manski_test.go.
func ExactBounds(q11, q01, pT1 float64) Bounds {
	return Bounds{L: q11 - q01 - pT1, U: q11 + (1 - pT1) - q01}
}

// Counts is the 2x2 table of one cohort: n units, n11 = (T=1,Y=1),
// n01 = (T=0,Y=1), n1 = (T=1).
type Counts struct {
	N, N11, N01, N1 int
}

func (c Counts) probs() (q11, q01, pT1 float64) {
	n := float64(c.N)
	return float64(c.N11) / n, float64(c.N01) / n, float64(c.N1) / n
}

// CountsBounds is the plug-in Manski interval of an observed 2x2 table.
func CountsBounds(c Counts) Bounds {
	q11, q01, pT1 := c.probs()
	return ExactBounds(q11, q01, pT1)
}

// Width returns U - L.
func (b Bounds) Width() float64 { return b.U - b.L }

// Contains reports whether x lies in [L, U].
func (b Bounds) Contains(x float64) bool { return x >= b.L && x <= b.U }
