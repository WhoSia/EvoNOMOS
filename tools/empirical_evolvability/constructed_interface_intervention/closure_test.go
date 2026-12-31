package main

import "testing"

func TestClosureInvariants(t *testing.T) {
	for _, k := range []int{1, 2, 4, 8} {
		for _, m := range []int{1, 3} {
			for _, arm := range arms {
				cr := measureClosure(render(arm, k, m, initialState(m)), k, m)
				el, eg := expectedClosure(arm, k, m)
				if cr.Local != el || cr.Global != eg {
					t.Fatalf("%s k=%d m=%d got local=%v global=%d want local=%v global=%d",
						arm, k, m, cr.Local, cr.Global, el, eg)
				}
			}
		}
	}
}

func TestPlaceboSharesConcreteGraph(t *testing.T) {
	a := measureClosure(render(armConcrete, 4, 3, initialState(3)), 4, 3)
	b := measureClosure(render(armPlacebo, 4, 3, initialState(3)), 4, 3)
	if a != b {
		t.Fatalf("placebo closure %v differs from concrete %v", b, a)
	}
}

func TestClosureSizeSimple(t *testing.T) {
	g := map[string][]string{"a": {"b"}, "b": {"c"}, "c": nil, "d": {"a"}}
	if got := closureSize(g, []string{"c"}); got != 4 {
		t.Fatalf("closure(c)=%d want 4", got)
	}
	if got := closureSize(g, []string{"a"}); got != 2 {
		t.Fatalf("closure(a)=%d want 2", got)
	}
}
