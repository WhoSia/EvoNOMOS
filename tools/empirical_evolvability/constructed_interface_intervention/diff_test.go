package main

import "testing"

func TestTokenDiffParam(t *testing.T) {
	a := "package p\n\nfunc F(x int) int { return x }\n"
	b := "package p\n\nfunc F(x, lo int) int { return x }\n"
	if got := tokenDiff(a, b); got != 2 {
		t.Fatalf("tokenDiff=%d want 2", got)
	}
	if got := tokenDiff(a, a); got != 0 {
		t.Fatalf("tokenDiff(a,a)=%d want 0", got)
	}
}

func TestDeclDiff(t *testing.T) {
	a := "package p\n\nfunc F(x int) int { return x }\n\nfunc G() int { return 1 }\n"
	b := "package p\n\nfunc F(x, lo int) int { return x }\n\nfunc G() int { return 1 }\n"
	if got := declDiff(a, b); got != 1 {
		t.Fatalf("declDiff=%d want 1", got)
	}
	c := a + "\nfunc H() int { return 2 }\n"
	if got := declDiff(a, c); got != 1 {
		t.Fatalf("declDiff added=%d want 1", got)
	}
}

func TestMeasuredCostsMatchPrediction(t *testing.T) {
	cache := costCache{}
	k, m := 2, 2
	evSpec := event{kind: kindSpecific, prov: 0}
	evCon := event{kind: kindContract, prov: -1}
	want := map[string][2][2]int{
		// arm: {specific {files, decls}, contract {files, decls}}
		armConcrete: {{3, 4}, {4, 4}},
		armDip:      {{1, 2}, {5, 5}},
		armOver:     {{1, 2}, {7, 7}},
		armPlacebo:  {{3, 5}, {4, 6}},
	}
	for _, arm := range arms {
		st := initialState(m)
		cs := costOf(cache, arm, k, m, st, evSpec)
		cc := costOf(cache, arm, k, m, st, evCon)
		if cs.Files != want[arm][0][0] || cs.Decls != want[arm][0][1] {
			t.Fatalf("%s specific got files=%d decls=%d want %v", arm, cs.Files, cs.Decls, want[arm][0])
		}
		if cc.Files != want[arm][1][0] || cc.Decls != want[arm][1][1] {
			t.Fatalf("%s contract got files=%d decls=%d want %v", arm, cc.Files, cc.Decls, want[arm][1])
		}
		if cs.Tokens <= 0 || cc.Tokens <= 0 {
			t.Fatalf("%s tokens must be positive", arm)
		}
	}
}

func TestPlaceboNotCheaperInTokens(t *testing.T) {
	cache := costCache{}
	k, m := 3, 2
	ev := event{kind: kindSpecific, prov: 1}
	c := costOf(cache, armConcrete, k, m, initialState(m), ev)
	p := costOf(cache, armPlacebo, k, m, initialState(m), ev)
	if p.Tokens <= c.Tokens || p.Files != c.Files {
		t.Fatalf("placebo tokens=%d files=%d, concrete tokens=%d files=%d", p.Tokens, p.Files, c.Tokens, c.Files)
	}
}
