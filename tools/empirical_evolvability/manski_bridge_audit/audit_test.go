package main

import (
	"encoding/json"
	"math"
	"testing"
)

func frozenPaths() Paths {
	return Paths{
		FieldPy:     "../interface_insertion_cochange/result.json",
		FieldGo:     "../interface_insertion_go_cochange/result.json",
		Constructed: "../constructed_interface_intervention/result.json",
	}
}

func TestRunAuditOnFrozenInputs(t *testing.T) {
	rep, err := RunAudit(frozenPaths())
	if err != nil {
		t.Fatal(err)
	}
	if !rep.Validation.AllOK || rep.Validation.QMaxAbsDiff != 0 {
		t.Fatalf("validation failed: %+v", rep.Validation)
	}
	if rep.Inputs[2].SHA256 != "18210066a47a4030bb9e0bc38027cbf24a2a4d6dcabb4db0bf9d0277d01b2a74" {
		t.Fatalf("constructed input sha256 drifted: %s", rep.Inputs[2].SHA256)
	}
	if rep.Manski.Eligible != 5 || math.Abs(rep.Manski.PooledPointWidth-1.0) > 1e-12 || !rep.Manski.PooledPointHasZero {
		t.Fatalf("pooled manski: %+v", rep.Manski)
	}
	if rep.Manski.PooledConservativeWidth <= 1.0 {
		t.Fatalf("conservative width %v must exceed 1", rep.Manski.PooledConservativeWidth)
	}
	for _, c := range rep.Manski.Cohorts {
		if math.Abs(c.Point.Width()-1.0) > 1e-12 || !c.Point.Contains(c.PlugInATE) || !c.PointHasZero {
			t.Fatalf("cohort %s point %+v plug-in %v", c.ID, c.Point, c.PlugInATE)
		}
	}
	if rep.FieldVerdicts["python"] != "INSUFFICIENT_COHORT/INSUFFICIENT_COHORT" ||
		rep.FieldVerdicts["go"] != "INSUFFICIENT_COHORT/INSUFFICIENT_COHORT" {
		t.Fatalf("field verdicts changed: %+v", rep.FieldVerdicts)
	}
	if rep.Verdict != "BRIDGE_GAP" || len(rep.Checks) != 7 {
		t.Fatalf("verdict %s with %d checks", rep.Verdict, len(rep.Checks))
	}
	if rep.Support[0].InSupport != 3 || rep.Support[0].AllIn || rep.Support[1].InSupport != 5 {
		t.Fatalf("support = %+v", rep.Support)
	}
	if rep.SMD[0].Balanced || rep.SMD[1].Balanced {
		t.Fatalf("smd unexpectedly balanced: %+v", rep.SMD)
	}
	if !(rep.LOODeltaQ.Full < 0) || !rep.LOODeltaQ.SignStable || !rep.LOOBinary.SignStable {
		t.Fatalf("loo: %+v / %+v", rep.LOODeltaQ, rep.LOOBinary)
	}
	if rep.Sign.Agree != 3 || rep.Sign.Disagree != 1 || rep.Sign.Tie != 1 {
		t.Fatalf("sign agreement = %d/%d/%d", rep.Sign.Agree, rep.Sign.Disagree, rep.Sign.Tie)
	}
	if rep.ConstructedGrid.DipCells != 88 || rep.ConstructedGrid.CellsTotal != 352 ||
		rep.ConstructedGrid.AnalyticMaxDev > 1e-12 {
		t.Fatalf("constructed grid = %+v", rep.ConstructedGrid)
	}
	s := rep.Sensitivity
	if math.Abs(s.Theta-rep.LOODeltaQ.Full) > 1e-15 || math.Abs(s.BreakdownDelta-math.Abs(s.Theta)) > 1e-15 ||
		!s.BreakdownCoversZero || len(s.Grid) != 13 {
		t.Fatalf("sensitivity = %+v", s)
	}
}

func TestRunAuditDeterministic(t *testing.T) {
	a, err := RunAudit(frozenPaths())
	if err != nil {
		t.Fatal(err)
	}
	b, err := RunAudit(frozenPaths())
	if err != nil {
		t.Fatal(err)
	}
	ba, _ := json.Marshal(a)
	bb, _ := json.Marshal(b)
	if string(ba) != string(bb) {
		t.Fatal("audit output is not deterministic")
	}
}
