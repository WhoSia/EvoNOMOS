package main

import (
	"math"
	"testing"
)

func TestBetaIncBasics(t *testing.T) {
	if got := betaInc(1, 1, 0.3); math.Abs(got-0.3) > 1e-12 {
		t.Fatalf("betaInc(1,1,0.3) = %v, want 0.3", got)
	}
	if got := betaInc(2, 1, 0.3); math.Abs(got-0.09) > 1e-12 {
		t.Fatalf("betaInc(2,1,0.3) = %v, want 0.09", got)
	}
	if got := betaInc(3, 3, 0.5); math.Abs(got-0.5) > 1e-12 {
		t.Fatalf("betaInc(3,3,0.5) = %v, want 0.5", got)
	}
	if got := betaInc(3, 4, 0.5); math.Abs(got-0.65625) > 1e-12 {
		t.Fatalf("betaInc(3,4,0.5) = %v, want 0.65625", got)
	}
	if betaInc(2, 3, 0) != 0 || betaInc(2, 3, 1) != 1 {
		t.Fatal("betaInc boundary values are not 0 and 1")
	}
}

func TestClopperPearsonKnown(t *testing.T) {
	cases := []struct {
		k, n   int
		lo, hi float64
	}{
		{5, 10, 0.187086, 0.812914},
		{0, 10, 0.0, 0.308497},
		{10, 10, 0.691503, 1.0},
		{1, 1, 0.025, 1.0},
		{0, 1, 0.0, 0.975},
	}
	for _, c := range cases {
		lo, hi := ClopperPearson(c.k, c.n, 0.05)
		if math.Abs(lo-c.lo) > 1e-5 || math.Abs(hi-c.hi) > 1e-5 {
			t.Fatalf("ClopperPearson(%d,%d) = [%v,%v], want [%v,%v]", c.k, c.n, lo, hi, c.lo, c.hi)
		}
	}
}

func TestClopperPearsonProperties(t *testing.T) {
	const n, alpha = 25, 0.05
	prevLo, prevHi := -1.0, -1.0
	for k := 0; k <= n; k++ {
		lo, hi := ClopperPearson(k, n, alpha)
		if lo < 0 || hi > 1 || lo > hi {
			t.Fatalf("k=%d: invalid interval [%v,%v]", k, lo, hi)
		}
		if lo < prevLo || hi < prevHi {
			t.Fatalf("k=%d: interval not monotone in k", k)
		}
		prevLo, prevHi = lo, hi
		loSym, hiSym := ClopperPearson(n-k, n, alpha)
		if math.Abs(lo-(1-hiSym)) > 1e-10 || math.Abs(hi-(1-loSym)) > 1e-10 {
			t.Fatalf("k=%d: symmetry with n-k failed: [%v,%v] vs mirrored [%v,%v]", k, lo, hi, 1-hiSym, 1-loSym)
		}
	}
	// wider than the plug-in interval and contains the point estimate
	lo, hi := ClopperPearson(5, 10, alpha)
	if !(lo < 0.5 && 0.5 < hi) {
		t.Fatalf("5/10 interval [%v,%v] does not straddle 0.5", lo, hi)
	}
}

func TestConservativeBoundsExceedsOne(t *testing.T) {
	b := ConservativeBounds(22, 1, 7, 4, 0.05)
	if b.Width() <= 1.0 {
		t.Fatalf("conservative width %v must exceed the point width 1", b.Width())
	}
	pt := CountsBounds(Counts{N: 22, N11: 1, N01: 7, N1: 4})
	if !(b.L <= pt.L && pt.U <= b.U) {
		t.Fatalf("conservative [%v,%v] does not enclose point [%v,%v]", b.L, b.U, pt.L, pt.U)
	}
}
