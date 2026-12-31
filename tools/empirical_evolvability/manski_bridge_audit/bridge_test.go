package main

import (
	"math"
	"testing"
)

func TestPooledManskiAveragesAndUnionBound(t *testing.T) {
	cs := []Cohort{
		{ID: "a", Repo: "r1", Lang: "python", K: 1, Counts: Counts{N: 22, N11: 1, N01: 7, N1: 4}},
		{ID: "b", Repo: "r2", Lang: "go", K: 3, Counts: Counts{N: 41, N11: 3, N01: 12, N1: 21}},
	}
	pt, cons, per := PooledManski(cs, 0.05)
	if len(per) != 2 || math.Abs(pt.Width()-1.0) > 1e-12 || cons.Width() <= 1.0 {
		t.Fatalf("pooled widths: point %v conservative %v", pt.Width(), cons.Width())
	}
	wantL := (per[0].Point.L + per[1].Point.L) / 2
	wantU := (per[0].Point.U + per[1].Point.U) / 2
	if math.Abs(pt.L-wantL) > 1e-12 || math.Abs(pt.U-wantU) > 1e-12 {
		t.Fatalf("pooled point %+v is not the mean of per-cohort bounds", pt)
	}
	for i, c := range cs {
		cb := ConservativeBounds(c.Counts.N, c.Counts.N11, c.Counts.N01, c.Counts.N1, 0.05/2)
		if math.Abs(per[i].Conservative.L-cb.L) > 1e-12 || math.Abs(per[i].Conservative.U-cb.U) > 1e-12 {
			t.Fatalf("cohort %d did not receive the alpha/k union-bound level", i)
		}
		if !per[i].Point.Contains(per[i].PlugInATE) {
			t.Fatalf("cohort %d plug-in ATE outside its point bounds", i)
		}
	}
}

func TestLeaveOneRepoOut(t *testing.T) {
	r := LeaveOneRepoOut("m", []repoVal{{"a", -0.1}, {"a", -0.2}, {"b", -0.3}, {"c", 0.0}})
	if math.Abs(r.Full-(-0.15)) > 1e-12 || r.FullSign != -1 || !r.SignStable {
		t.Fatalf("unexpected full/stable result: %+v", r)
	}
	want := map[string]float64{"a": -0.15, "b": -0.1, "c": -0.2}
	for _, e := range r.Entries {
		if math.Abs(e.Mean-want[e.DroppedRepo]) > 1e-12 || e.Sign != -1 {
			t.Fatalf("drop %s: %+v, want %v", e.DroppedRepo, e, want[e.DroppedRepo])
		}
	}
	if math.Abs(r.MinMean-(-0.2)) > 1e-12 || math.Abs(r.MaxMean-(-0.1)) > 1e-12 {
		t.Fatalf("LOO range [%v,%v] wrong", r.MinMean, r.MaxMean)
	}
	r2 := LeaveOneRepoOut("m", []repoVal{{"a", -0.1}, {"b", 10.0}})
	if r2.SignStable {
		t.Fatal("dropping the dominant repo flips the sign; SignStable must be false")
	}
}

func TestSupportAndSMD(t *testing.T) {
	sk := SupportK([]int{1, 2, 4, 8}, []int{1, 2, 2, 3, 3})
	if sk.InSupport != 3 || sk.Total != 5 || sk.AllIn {
		t.Fatalf("SupportK = %+v", sk)
	}
	sr := SupportR(0, 1, []float64{0.5, 1.0, 1.2})
	if sr.InSupport != 2 || sr.AllIn {
		t.Fatalf("SupportR = %+v", sr)
	}
	if d := StandardizedMeanDifference("x", []float64{1, 1}, []float64{1, 1}); d.SMD != 0 || !d.Balanced {
		t.Fatalf("identical groups SMD = %+v", d)
	}
	d := StandardizedMeanDifference("k", []float64{1, 2, 4, 8}, []float64{1, 2, 2, 3, 3})
	if d.MeanConstructed != 3.75 || math.Abs(d.MeanField-2.2) > 1e-12 || d.Balanced {
		t.Fatalf("k SMD = %+v", d)
	}
}

func TestSensitivityCorridor(t *testing.T) {
	s := SensitivityCorridor(-0.1157, []float64{0, 0.05, 0.1, 0.15})
	if s.BreakdownDelta != 0.1157 || !s.BreakdownCoversZero {
		t.Fatalf("breakdown = %v covers=%v", s.BreakdownDelta, s.BreakdownCoversZero)
	}
	if s.Grid[0].CoversZero || s.Grid[2].CoversZero || !s.Grid[3].CoversZero {
		t.Fatalf("grid covers_zero wrong: %+v", s.Grid)
	}
	if math.Abs(s.Grid[1].Lower-(-0.1657)) > 1e-12 || math.Abs(s.Grid[1].Upper-(-0.0657)) > 1e-12 {
		t.Fatalf("corridor endpoints = %+v", s.Grid[1])
	}
	if s2 := SensitivityCorridor(0.2, []float64{0.2}); !s2.Grid[0].CoversZero || s2.BreakdownDelta != 0.2 {
		t.Fatalf("positive theta breakdown = %+v", s2)
	}
}

func TestSignAgreementOf(t *testing.T) {
	row := func(dq float64) FieldRow {
		return FieldRow{Repo: "r", Provider: "p", K: 1, NSpecBefore: 3, NSpecAfter: 3, DeltaQ: dq}
	}
	sa := SignAgreementOf([]FieldRow{row(-0.1), row(0.1), row(0)})
	if sa.Agree != 1 || sa.Disagree != 1 || sa.Tie != 1 {
		t.Fatalf("sign agreement counts = %+v", sa)
	}
	if sa.Rows[0].PredictedSign != -1 || sa.Rows[0].Threshold != 0.5 {
		t.Fatalf("prediction row = %+v", sa.Rows[0])
	}
}
