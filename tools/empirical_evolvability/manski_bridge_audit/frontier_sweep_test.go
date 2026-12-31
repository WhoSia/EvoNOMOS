package main

import (
	"math"
	"testing"
)

func TestManskiFrontierSweep(t *testing.T) {
	cs := []Cohort{
		{ID: "a", Counts: Counts{N: 10, N11: 0, N01: 5, N1: 5}},
		{ID: "b", Counts: Counts{N: 100, N11: 40, N01: 10, N1: 60}},
	}
	f := ManskiFrontierOf(cs, []float64{0, 0.1, 0.35, 0.7, 1.0})
	if math.Abs(f.PooledLower-(-0.65)) > 1e-12 || math.Abs(f.PooledUpperNone-0.35) > 1e-12 {
		t.Fatalf("pooled bounds = %v/%v", f.PooledLower, f.PooledUpperNone)
	}
	if math.Abs(f.PooledBreakdownDelta-0.7) > 1e-12 || f.Cohorts[0].BreakdownExact != "0" || f.Cohorts[1].BreakdownExact != "7/10" {
		t.Fatalf("breakdown = %v %+v", f.PooledBreakdownDelta, f.Cohorts)
	}
	want := []float64{0, 0.05, 0.175, 0.35, 0.35}
	prev := -1.0
	for i, p := range f.Sweep {
		if math.Abs(p.PooledUpper-want[i]) > 1e-12 || p.PooledUpper < prev || p.PooledUpper > f.PooledUpperNone+1e-15 {
			t.Fatalf("sweep[%d] = %+v, want %v", i, p, want[i])
		}
		if math.Abs(p.PooledTighten-(f.PooledUpperNone-p.PooledUpper)) > 1e-12 {
			t.Fatalf("tightening[%d] = %v", i, p.PooledTighten)
		}
		prev = p.PooledUpper
	}
}
