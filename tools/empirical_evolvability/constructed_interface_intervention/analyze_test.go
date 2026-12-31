package main

import (
	"math"
	"testing"
)

func TestAnalyticAndPredFiles(t *testing.T) {
	if got := analyticEdit("dip-concrete", 1, 0); got != 1 {
		t.Fatalf("dip at r=0: %v", got)
	}
	if got := analyticEdit("dip-concrete", 3, 1); got != -3 {
		t.Fatalf("dip at r=1: %v", got)
	}
	if got := analyticEdit("placebo-concrete", 4, 0.5); got != 0 {
		t.Fatalf("placebo analytic: %v", got)
	}
	if got := analyticEdit("over-dip", 2, 0.25); got != 1.5 {
		t.Fatalf("over-dip analytic: %v", got)
	}
	if predFiles(armPlacebo, 3, 2, kindSpecific) != 4 || predFiles(armPlacebo, 3, 2, kindContract) != 5 {
		t.Fatal("placebo edit counts")
	}
	if predFiles(armOver, 3, 2, kindContract) != 9 {
		t.Fatalf("over contract edits: %d", predFiles(armOver, 3, 2, kindContract))
	}
}

func TestRunOneCellSmall(t *testing.T) {
	cache := costCache{}
	cells, armCosts, flags := runOneCell(cache, 1, 1, 0.5)
	if len(cells) != len(compOrder) || len(armCosts) != len(arms) {
		t.Fatalf("cells=%d armCosts=%d", len(cells), len(armCosts))
	}
	if flags.EditCountMismatch != 0 || flags.PlaceboViolations != 0 || flags.DeclEqEditViolation != 0 {
		t.Fatalf("flags: %+v", flags)
	}
	for _, c := range cells {
		if c.Comp == "placebo-concrete" && (c.Edit.Mean != 0 || c.Edit.Credited) {
			t.Fatalf("placebo not null: %+v", c.Edit)
		}
		if math.Abs(c.Edit.Mean-c.Analytic) > 1.0 {
			t.Fatalf("%s mean %.3f analytic %.3f", c.Comp, c.Edit.Mean, c.Analytic)
		}
	}
}

func TestFootprint(t *testing.T) {
	f := footprint(armPlacebo, 4, 2)
	if f["changed"] != 6 {
		t.Fatalf("placebo footprint k=4 m=2 changed=%d want 6", f["changed"])
	}
	if footprint(armConcrete, 4, 2)["changed"] != 0 {
		t.Fatal("concrete footprint must be 0")
	}
}
