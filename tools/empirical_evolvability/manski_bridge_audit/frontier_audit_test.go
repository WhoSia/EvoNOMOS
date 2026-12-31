package main

import (
	"math"
	"testing"
)

func TestFrontierOnFrozenAudit(t *testing.T) {
	rep, err := RunAudit(frozenPaths())
	if err != nil {
		t.Fatal(err)
	}
	f := ManskiFrontierOf(CohortsOf(rep.Manski.Cohorts), FrontierDeltas())
	if len(f.Cohorts) != 5 || len(f.Sweep) != 15 {
		t.Fatalf("cohorts=%d sweep=%d", len(f.Cohorts), len(f.Sweep))
	}
	if math.Abs(f.PooledLower-rep.Manski.PooledPoint.L) > 1e-15 ||
		math.Abs(f.PooledUpperNone-rep.Manski.PooledPoint.U) > 1e-15 {
		t.Fatalf("pooled bounds %v/%v != %+v", f.PooledLower, f.PooledUpperNone, rep.Manski.PooledPoint)
	}
	wantExact := []string{"6/11", "7/13", "5/12", "11/41", "31/47"}
	for i, cf := range f.Cohorts {
		if cf.BreakdownExact != wantExact[i] || cf.BreakdownDelta != cf.UpperNone {
			t.Fatalf("cohort %d frontier %+v, want exact %s", i, cf, wantExact[i])
		}
	}
	if f.PooledBreakdownDelta != f.Cohorts[4].UpperNone {
		t.Fatalf("pooled breakdown %v != max U %v", f.PooledBreakdownDelta, f.Cohorts[4].UpperNone)
	}
	if f.Sweep[0].PooledUpper != 0 || math.Abs(f.Sweep[0].PooledTighten-f.PooledUpperNone) > 1e-15 {
		t.Fatalf("delta 0 sweep %+v", f.Sweep[0])
	}
	last := f.Sweep[len(f.Sweep)-1]
	if math.Abs(last.PooledUpper-f.PooledUpperNone) > 1e-12 || last.PooledTighten > 1e-12 {
		t.Fatalf("delta %.2f sweep %+v did not recover the no-assumption U", last.Delta, last)
	}
	for _, s := range f.Sweep {
		if s.PooledUpper < 0 || s.PooledUpper > f.PooledUpperNone+1e-15 {
			t.Fatalf("sweep point out of range: %+v", s)
		}
	}
	if rep.Verdict != "BRIDGE_GAP" || !rep.Manski.PooledPointHasZero {
		t.Fatalf("verdict drifted: %s", rep.Verdict)
	}
}
