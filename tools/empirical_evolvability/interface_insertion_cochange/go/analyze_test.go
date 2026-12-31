package main

import (
	"math"
	"testing"
)

func approx(t *testing.T, name string, got, want float64) {
	t.Helper()
	if math.Abs(got-want) > 1e-12 {
		t.Fatalf("%s = %v, want %v", name, got, want)
	}
}

func mkEvent(cls string, cost int) Event {
	ctrl := 0.1
	return Event{Class: cls, Cost: cost, CtrlRate: &ctrl}
}

// TestAnalyzePooledPass mirrors test_analyze_pooled_pass with golden values from Python.
func TestAnalyzePooledPass(t *testing.T) {
	ivs := []*Intervention{}
	for n := 0; n < 6; n++ {
		before := []Event{mkEvent("specific", 1), mkEvent("specific", 1), mkEvent("specific", 1), mkEvent("contract", 1)}
		after := []Event{mkEvent("specific", 0), mkEvent("specific", 0), mkEvent("specific", 0), mkEvent("contract", 2)}
		ivs = append(ivs, &Intervention{Commit: string(rune('0' + n)), Clients: []string{"a", "b"},
			Before: before, After: after})
	}
	s := analyze(ivs)
	if s.vals["verdict_H1"] != "PASS" || s.vals["verdict_H2"] != "PASS" {
		t.Fatalf("verdicts = %v %v", s.vals["verdict_H1"], s.vals["verdict_H2"])
	}
	if s.vals["H1_trend_confounded"] != false {
		t.Fatalf("H1_trend_confounded = %v", s.vals["H1_trend_confounded"])
	}
	approx(t, "D_spec", s.vals["D_spec"].(float64), -0.5)
	approx(t, "D_ctrl", *s.vals["D_ctrl"].(*float64), 0.0)
	approx(t, "D_con", s.vals["D_con"].(float64), 0.5)
	approx(t, "H3", s.vals["H3_r_star_exploratory"].(float64), 0.5)
	approx(t, "closure", s.vals["closure_threshold_1_over_k_plus_1"].(float64), 1.0/3.0)
	if s.vals["median_k"] != 2 {
		t.Fatalf("median_k = %v", s.vals["median_k"])
	}
	ci := s.vals["D_spec_boot95"].([2]*float64)
	approx(t, "D_spec_lo", *ci[0], -0.5)
	approx(t, "D_spec_hi", *ci[1], -0.5)
	st := ivs[0].Stats
	approx(t, "q_before_specific", *st.QBeforeSpecific, 0.5)
	approx(t, "q_after_specific", *st.QAfterSpecific, 0.0)
	approx(t, "ctrl_before_specific", *st.CtrlBeforeSpecific, 0.10000000000000002)
}
