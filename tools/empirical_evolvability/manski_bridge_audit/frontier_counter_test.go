package main

import (
	"math"
	"testing"
)

// Counterexample: MTR(0) = [L, 0] excludes a positive plug-in ATE. The
// assumption is a directional claim, not free tightening, and MTR never
// raises the lower bound.
func TestMTRDirectionalCounterexample(t *testing.T) {
	c := Cohort{ID: "pos", Counts: Counts{N: 100, N11: 40, N01: 10, N1: 60}}
	q11, q01, pT1 := c.Counts.probs()
	b := ExactBounds(q11, q01, pT1)
	plug := q11/pT1 - q01/(1-pT1)
	if math.Abs(b.L-(-0.3)) > 1e-12 || math.Abs(b.U-0.7) > 1e-12 || math.Abs(plug-5.0/12.0) > 1e-12 {
		t.Fatalf("bounds %+v plug %v", b, plug)
	}
	if MTRUpper(0, b.U) != 0 || b.L >= 0 || !b.Contains(plug) {
		t.Fatal("MTR(0) must be [L, 0] and the plug-in lies in the no-assumption set")
	}
	if MTRUpper(plug, b.U) < plug || MTRUpper(plug-0.01, b.U) >= plug {
		t.Fatalf("plug-in must re-enter the MTR set exactly at delta = %v", plug)
	}
}

// Counterexample: an all-discordant table already has U = 0, so MTR adds nothing
// and its breakdown point is 0.
func TestMTRZeroGainCounterexample(t *testing.T) {
	c := Cohort{ID: "disc", Counts: Counts{N: 10, N11: 0, N01: 5, N1: 5}}
	f := ManskiFrontierOf([]Cohort{c}, []float64{0, 0.5})
	if f.PooledBreakdownDelta != 0 || f.Cohorts[0].BreakdownExact != "0" || f.Sweep[1].PooledTighten != 0 {
		t.Fatalf("all-discordant frontier = %+v", f)
	}
}

// Moving mass into the q01 discordant cell lowers the breakdown point one-for-one.
func TestQ01ShiftLowersBreakdownOneForOne(t *testing.T) {
	base := Counts{N: 100, N11: 30, N01: 10, N1: 50}
	shift := Counts{N: 100, N11: 25, N01: 15, N1: 50}
	if ExactBreakdown(base).RatString() != "7/10" || ExactBreakdown(shift).RatString() != "3/5" {
		t.Fatalf("exact: %s vs %s", ExactBreakdown(base).RatString(), ExactBreakdown(shift).RatString())
	}
	if d := CountsBounds(base).U - CountsBounds(shift).U; math.Abs(d-0.1) > 1e-12 {
		t.Fatalf("breakdown drop = %v, want 0.1 = 10/100", d)
	}
	if math.Abs(MTRUpper(0.6, CountsBounds(shift).U)-0.6) > 1e-12 {
		t.Fatal("MTRUpper must equal delta below saturation")
	}
}
