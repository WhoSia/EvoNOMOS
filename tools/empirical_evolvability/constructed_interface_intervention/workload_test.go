package main

import "testing"

func TestGenEventsDeterministic(t *testing.T) {
	seed := replicateSeed(2, 3, 0.4, 7)
	a := genEvents(seed, 3, 0.4)
	b := genEvents(seed, 3, 0.4)
	if len(a) != eventsPer {
		t.Fatalf("len=%d want %d", len(a), eventsPer)
	}
	for i := range a {
		if a[i] != b[i] {
			t.Fatalf("event %d differs: %v vs %v", i, a[i], b[i])
		}
	}
	c := genEvents(replicateSeed(2, 3, 0.4, 8), 3, 0.4)
	same := true
	for i := range a {
		if a[i] != c[i] {
			same = false
		}
	}
	if same {
		t.Fatal("different replicate seeds produced identical events")
	}
}

func TestGenEventsRatesAndProviders(t *testing.T) {
	allSpec := genEvents(11, 3, 1.0)
	allCon := genEvents(11, 3, 0.0)
	for _, ev := range allSpec {
		if ev.kind != kindSpecific || ev.prov < 0 || ev.prov >= 3 {
			t.Fatalf("bad specific event %+v", ev)
		}
	}
	for _, ev := range allCon {
		if ev.kind != kindContract {
			t.Fatalf("bad contract event %+v", ev)
		}
	}
	// Pooled rate over 40 replicates at r=0.3 should be close to 0.3.
	spec, total := 0, 0
	for rep := 0; rep < replicates; rep++ {
		for _, ev := range genEvents(replicateSeed(1, 1, 0.3, rep), 1, 0.3) {
			total++
			if ev.kind == kindSpecific {
				spec++
			}
		}
	}
	rate := float64(spec) / float64(total)
	if rate < 0.25 || rate > 0.35 {
		t.Fatalf("pooled specific rate=%.3f want near 0.3", rate)
	}
}
