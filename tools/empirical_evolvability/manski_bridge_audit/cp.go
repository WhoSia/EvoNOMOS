package main

// ClopperPearson is the exact two-sided (1-alpha) binomial confidence interval
// for k successes in n trials: [B(alpha/2; k, n-k+1), B(1-alpha/2; k+1, n-k)].
// k = 0 gives lo = 0 and k = n gives hi = 1.
func ClopperPearson(k, n int, alpha float64) (lo, hi float64) {
	if k > 0 {
		lo = betaQuantile(float64(k), float64(n-k+1), alpha/2)
	}
	if k < n {
		hi = betaQuantile(float64(k+1), float64(n-k), 1-alpha/2)
	} else {
		hi = 1
	}
	return lo, hi
}

// ConservativeBounds is the Clopper-Pearson outer bound of the Manski interval
// with a Bonferroni union bound over the three estimated proportions (q11,
// q01, P(T=1)): each gets level alpha/3, and P(T=0) = 1 - P(T=1) mirrors the
// P(T=1) interval. outer L = l11 - u01 - u1, outer U = u11 + (1 - l1) - l01.
func ConservativeBounds(n, n11, n01, n1 int, alpha float64) Bounds {
	a := alpha / 3
	l11, u11 := ClopperPearson(n11, n, a)
	l01, u01 := ClopperPearson(n01, n, a)
	l1, u1 := ClopperPearson(n1, n, a)
	return Bounds{L: l11 - u01 - u1, U: u11 + (1 - l1) - l01}
}
