package main

import (
	"math"
	"testing"
)

func TestMTRUpperBoundary(t *testing.T) {
	if MTRUpper(0, 0.5) != 0 || MTRUpper(0.2, 0.5) != 0.2 || MTRUpper(0.7, 0.5) != 0.5 || MTRUpper(-0.1, 0.5) != 0 {
		t.Fatal("MTRUpper boundary values wrong")
	}
	for _, d := range FrontierDeltas() {
		u := MTRUpper(d, 0.7)
		if u < 0 || u > 0.7 || u > math.Max(d, 0)+1e-15 {
			t.Fatalf("MTRUpper(%v,0.7)=%v outside [0, min(delta,U)]", d, u)
		}
	}
}

func TestExactBreakdownRational(t *testing.T) {
	c := Counts{N: 3, N11: 0, N01: 1, N1: 0}
	ex := ExactBreakdown(c)
	if ex.RatString() != "2/3" {
		t.Fatalf("exact breakdown = %s, want 2/3", ex.RatString())
	}
	f, _ := ex.Float64()
	if b := CountsBounds(c); math.Abs(b.U-f) > 1e-15 || math.Abs(b.U-2.0/3.0) > 1e-15 {
		t.Fatalf("U=%v float(exact)=%v", b.U, f)
	}
	if got := ExactBreakdown(Counts{N: 47, N11: 0, N01: 0, N1: 16}).RatString(); got != "31/47" {
		t.Fatalf("testify exact breakdown = %s, want 31/47", got)
	}
}
