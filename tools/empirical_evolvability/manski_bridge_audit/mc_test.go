package main

import (
	"math"
	"testing"
)

// lcg is a fixed-seed 64-bit linear congruential generator for deterministic
// Monte Carlo tests.
type lcg struct{ s uint64 }

func (g *lcg) next() float64 {
	g.s = g.s*6364136223846793005 + 1442695040888963407
	return float64(g.s>>11) / float64(uint64(1)<<53)
}

func binom(g *lcg, n int, p float64) int {
	c := 0
	for i := 0; i < n; i++ {
		if g.next() < p {
			c++
		}
	}
	return c
}

// TestMonteCarloBoundsContainTrueATE draws full potential-outcome populations
// (T, Y(1), Y(0)) and checks L <= ATE_true <= U on every draw, plus sharpness.
func TestMonteCarloBoundsContainTrueATE(t *testing.T) {
	g := &lcg{s: 12345}
	for i := 0; i < 100000; i++ {
		p, a, b, c, d := g.next(), g.next(), g.next(), g.next(), g.next()
		// a=P(Y(1)=1|T=1), b=P(Y(0)=1|T=1), c=P(Y(1)=1|T=0), d=P(Y(0)=1|T=0)
		ate := p*a + (1-p)*c - p*b - (1-p)*d
		bl := ExactBounds(p*a, (1-p)*d, p)
		if !bl.Contains(ate) {
			t.Fatalf("draw %d: ATE %v outside %+v", i, ate, bl)
		}
		// sharpness: the worst cases b=1,c=0 and b=0,c=1 attain L and U
		atL := p*a + (1-p)*0 - p*1 - (1-p)*d
		atU := p*a + (1-p)*1 - p*0 - (1-p)*d
		if math.Abs(atL-bl.L) > 1e-12 || math.Abs(atU-bl.U) > 1e-12 {
			t.Fatalf("bounds not attained: L=%v atL=%v U=%v atU=%v", bl.L, atL, bl.U, atU)
		}
	}
}

// TestConservativeCoverage checks the Clopper-Pearson outer bound (alpha=0.05,
// Bonferroni over 3 proportions) covers the true ATE in at least 95% of samples.
func TestConservativeCoverage(t *testing.T) {
	g := &lcg{s: 99}
	const pT, r1, r0 = 0.5, 0.30, 0.20
	const n, reps = 60, 1500
	trueATE := r1 - r0
	covered, valid, plugInInside := 0, 0, 0
	for i := 0; i < reps; i++ {
		n1 := binom(g, n, pT)
		if n1 == 0 || n1 == n {
			continue
		}
		n11 := binom(g, n1, r1)
		n01 := binom(g, n-n1, r0)
		valid++
		if ConservativeBounds(n, n11, n01, n1, 0.05).Contains(trueATE) {
			covered++
		}
		pt := CountsBounds(Counts{N: n, N11: n11, N01: n01, N1: n1})
		plug := float64(n11)/float64(n1) - float64(n01)/float64(n-n1)
		if pt.Contains(plug) {
			plugInInside++
		}
	}
	if covered < int(0.95*float64(valid)) {
		t.Fatalf("conservative coverage %d/%d below 95%%", covered, valid)
	}
	if plugInInside != valid {
		t.Fatalf("plug-in ATE outside the plug-in Manski interval in %d of %d samples", valid-plugInInside, valid)
	}
	t.Logf("conservative coverage %d/%d, plug-in inside point bounds %d/%d", covered, valid, plugInInside, valid)
}
