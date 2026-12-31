package main

// betaQuantile returns the x with betaInc(a, b, x) == p by bisection; I_x(a, b)
// is continuous and strictly increasing on (0, 1) for a, b > 0.
func betaQuantile(a, b, p float64) float64 {
	lo, hi := 0.0, 1.0
	for i := 0; i < 200; i++ {
		mid := 0.5 * (lo + hi)
		if betaInc(a, b, mid) < p {
			lo = mid
		} else {
			hi = mid
		}
		if hi-lo < 1e-16 {
			break
		}
	}
	return 0.5 * (lo + hi)
}
