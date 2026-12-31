package main

import (
	"math"
	"testing"
)

func TestBoundsWidthIdentity(t *testing.T) {
	g := &lcg{s: 20261231}
	for i := 0; i < 100000; i++ {
		pT1 := g.next()
		q11 := g.next() * pT1
		q01 := g.next() * (1 - pT1)
		b := ExactBounds(q11, q01, pT1)
		if math.Abs(b.Width()-1.0) > 1e-12 {
			t.Fatalf("width %v != 1 for q11=%v q01=%v pT1=%v", b.Width(), q11, q01, pT1)
		}
	}
	// dyadic values: the identity is exact in binary floating point
	for _, p := range []float64{0, 0.125, 0.25, 0.5, 0.75, 1} {
		for _, q11 := range []float64{0, 0.125, 0.25, 0.5} {
			if q11 > p {
				continue
			}
			if w := ExactBounds(q11, 0.125, p).Width(); w != 1.0 {
				t.Fatalf("dyadic width %v != 1.0 exactly (q11=%v pT1=%v)", w, q11, p)
			}
		}
	}
}

func TestExactBoundsExtremes(t *testing.T) {
	cases := []struct {
		q11, q01, pT1 float64
		want          Bounds
	}{
		{1, 0, 1, Bounds{0, 1}},            // everyone treated and Y=1
		{0, 0.25, 0, Bounds{-0.25, 0.75}},  // nobody treated
		{0, 0, 0.5, Bounds{-0.5, 0.5}},     // no outcome observed
		{0.5, 0.5, 0.5, Bounds{-0.5, 0.5}}, // balanced table
	}
	for _, c := range cases {
		got := ExactBounds(c.q11, c.q01, c.pT1)
		if math.Abs(got.L-c.want.L) > 1e-12 || math.Abs(got.U-c.want.U) > 1e-12 {
			t.Fatalf("ExactBounds(%v,%v,%v) = %+v, want %+v", c.q11, c.q01, c.pT1, got, c.want)
		}
	}
	// httpx/dispatch/http2.py table: n=22 n11=1 n01=7 n1=4
	b := CountsBounds(Counts{N: 22, N11: 1, N01: 7, N1: 4})
	if math.Abs(b.L-(-10.0/22.0)) > 1e-12 || math.Abs(b.U-(12.0/22.0)) > 1e-12 {
		t.Fatalf("CountsBounds = %+v, want [-10/22, 12/22]", b)
	}
}

// TestQ10TypoMissesTrueATE is the negative control: using q_10 = P(T=1,Y=0)
// in place of q_01 keeps U-L = 1 but misses the true ATE.
func TestQ10TypoMissesTrueATE(t *testing.T) {
	g := &lcg{s: 7}
	miss, n := 0, 50000
	for i := 0; i < n; i++ {
		p, a, b, c, d := g.next(), g.next(), g.next(), g.next(), g.next()
		q11, q01 := p*a, (1-p)*d
		ate := p*a + (1-p)*c - p*b - (1-p)*d
		if good := ExactBounds(q11, q01, p); !good.Contains(ate) {
			t.Fatalf("exact bound missed true ATE %v: %+v", ate, good)
		}
		q10 := p - q11
		bad := Bounds{L: q11 - q10 - p, U: q11 + (1 - p) - q10}
		if math.Abs(bad.Width()-1.0) > 1e-12 {
			t.Fatalf("q_10 variant width %v != 1", bad.Width())
		}
		if !bad.Contains(ate) {
			miss++
		}
	}
	if miss == 0 {
		t.Fatal("q_10 typo never missed the true ATE; the negative control is vacuous")
	}
	t.Logf("q_10 typo missed ATE in %d of %d draws (%.1f%%)", miss, n, 100*float64(miss)/float64(n))
	// conditional risks are not a lower bound: p=.8 a=.9 b=1 c=0 d=.1
	ate := 0.8*0.9 + 0.2*0 - 0.8*1 - 0.2*0.1    // -0.10
	if lCond := 0.9 - 0.1 - 0.8; lCond <= ate { // 0.0 > -0.10
		t.Fatalf("conditional-risk counterexample broken: lCond=%v ate=%v", lCond, ate)
	}
}
