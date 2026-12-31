package main

import (
	"go/parser"
	"go/token"
	"reflect"
	"testing"
)

func TestRenderParses(t *testing.T) {
	for _, arm := range arms {
		for _, k := range []int{1, 2} {
			for _, m := range []int{1, 2} {
				st := initialState(m)
				st.contract2 = true
				if m > 1 {
					st.prep2[m-1] = true
				}
				files := render(arm, k, m, st)
				for path, src := range files {
					if _, err := parser.ParseFile(token.NewFileSet(), path, src, parser.AllErrors); err != nil {
						t.Fatalf("%s %s k=%d m=%d: %v", arm, path, k, m, err)
					}
				}
			}
		}
	}
}

func TestRenderDeterministic(t *testing.T) {
	for _, arm := range arms {
		a := render(arm, 2, 2, initialState(2))
		b := render(arm, 2, 2, initialState(2))
		if !reflect.DeepEqual(a, b) {
			t.Fatalf("%s render is not deterministic", arm)
		}
	}
}

func TestRenderArmFileSets(t *testing.T) {
	if got := len(render(armConcrete, 2, 2, initialState(2))); got != 5 {
		t.Fatalf("concrete files=%d want 5", got)
	}
	if got := len(render(armDip, 2, 2, initialState(2))); got != 6 {
		t.Fatalf("dip files=%d want 6", got)
	}
	if got := len(render(armOver, 2, 2, initialState(2))); got != 8 {
		t.Fatalf("over files=%d want 8", got)
	}
	if got := len(render(armPlacebo, 2, 2, initialState(2))); got != 5 {
		t.Fatalf("placebo files=%d want 5", got)
	}
}
