package main

import (
	"reflect"
	"testing"
)

func TestDetectsSingleIntervention(t *testing.T) {
	repo := buildSyntheticRepo(t)
	blobs := mustBlobs(t, repo)
	hist := history(repo)
	ivs := interventions(repo, blobs, hist)
	if len(ivs) != 1 {
		t.Fatalf("want 1 intervention, got %d", len(ivs))
	}
	iv := ivs[0]
	if iv.Provider != "pkg/prov.py" {
		t.Fatalf("provider = %q", iv.Provider)
	}
	if !reflect.DeepEqual(iv.Interfaces, []string{"pkg/iface.py"}) {
		t.Fatalf("interfaces = %v", iv.Interfaces)
	}
	if !reflect.DeepEqual(iv.Clients, []string{"pkg/a.py", "pkg/b.py"}) {
		t.Fatalf("clients = %v", iv.Clients)
	}
}

func TestWindowsAndClasses(t *testing.T) {
	repo := buildSyntheticRepo(t)
	blobs := mustBlobs(t, repo)
	hist := history(repo)
	ivs := interventions(repo, blobs, hist)
	if len(ivs) != 1 {
		t.Fatalf("want 1 intervention, got %d", len(ivs))
	}
	iv := ivs[0]
	before := windowEvents(blobs, hist, iv, false)
	after := windowEvents(blobs, hist, iv, true)
	var bClasses, aClasses []string
	var bCosts, aCosts []int
	for _, e := range before {
		bClasses = append(bClasses, e.Class)
		bCosts = append(bCosts, e.Cost)
	}
	for _, e := range after {
		aClasses = append(aClasses, e.Class)
		aCosts = append(aCosts, e.Cost)
	}
	if !reflect.DeepEqual(bClasses, []string{"specific", "specific", "specific"}) {
		t.Fatalf("before classes = %v", bClasses)
	}
	if !reflect.DeepEqual(bCosts, []int{1, 1, 1}) {
		t.Fatalf("before costs = %v", bCosts)
	}
	if !reflect.DeepEqual(aClasses, []string{"specific", "specific", "specific", "contract"}) {
		t.Fatalf("after classes = %v", aClasses)
	}
	if !reflect.DeepEqual(aCosts, []int{0, 0, 0, 1}) {
		t.Fatalf("after costs = %v", aCosts)
	}
}

func TestCohortMinimum(t *testing.T) {
	repo := buildSyntheticRepo(t)
	blobs := mustBlobs(t, repo)
	hist := history(repo)
	ivs := interventions(repo, blobs, hist)
	for _, iv := range ivs {
		iv.Before = windowEvents(blobs, hist, iv, false)
		iv.After = windowEvents(blobs, hist, iv, true)
	}
	s := analyze(ivs)
	if s.vals["eligible"] != 1 {
		t.Fatalf("eligible = %v", s.vals["eligible"])
	}
	if s.vals["verdict_H1"] != "INSUFFICIENT_COHORT" || s.vals["verdict_H2"] != "INSUFFICIENT_COHORT" {
		t.Fatalf("verdicts = %v %v", s.vals["verdict_H1"], s.vals["verdict_H2"])
	}
	st := ivs[0].Stats
	if d := *st.QBeforeSpecific - 0.5; d > 1e-12 || d < -1e-12 {
		t.Fatalf("q_before_specific = %v", *st.QBeforeSpecific)
	}
	if *st.QAfterSpecific != 0.0 {
		t.Fatalf("q_after_specific = %v", *st.QAfterSpecific)
	}
}
