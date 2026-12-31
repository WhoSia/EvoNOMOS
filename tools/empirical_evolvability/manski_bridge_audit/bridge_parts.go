package main

import "math"

// attachBridge adds the constructed-grid covariate checks, leave-one-repo-out
// stability, sign agreement and delta-sensitivity to the report.
func attachBridge(rep *AuditReport, elig []FieldRow, con constructedScan) {
	dip := DipCells(con.Cells)
	gridK := GridK(dip)
	rLo, rHi := math.Inf(1), math.Inf(-1)
	ck := make([]float64, 0, len(dip))
	cr := make([]float64, 0, len(dip))
	for _, c := range dip {
		ck = append(ck, float64(c.K))
		cr = append(cr, c.R)
		rLo, rHi = math.Min(rLo, c.R), math.Max(rHi, c.R)
	}
	fk := make([]float64, 0, len(elig))
	fr := make([]float64, 0, len(elig))
	fkVals := make([]int, 0, len(elig))
	dq := make([]repoVal, 0, len(elig))
	bd := make([]repoVal, 0, len(elig))
	for _, r := range elig {
		fk = append(fk, float64(r.K))
		fr = append(fr, r.RHat())
		fkVals = append(fkVals, r.K)
		dq = append(dq, repoVal{Repo: r.Repo, Val: r.DeltaQ})
		bd = append(bd, repoVal{Repo: r.Repo, Val: r.BinaryDelta()})
	}
	rep.ConstructedGrid = ConstructedGrid{
		DipCells: len(dip), CellsTotal: len(con.Cells), K: gridK, RMin: rLo, RMax: rHi,
		AnalyticMaxDev: AnalyticDev(dip), ProtocolCommit: con.ProtocolCommit,
	}
	rep.Support = []SupportResult{SupportK(gridK, fkVals), SupportR(rLo, rHi, fr)}
	rep.SMD = []SMDResult{
		StandardizedMeanDifference("k", ck, fk),
		StandardizedMeanDifference("r", cr, fr),
	}
	rep.LOODeltaQ = LeaveOneRepoOut("mean delta q_specific (after - before)", dq)
	rep.LOOBinary = LeaveOneRepoOut("mean binary plug-in difference P(costly|after) - P(costly|before)", bd)
	rep.Sign = SignAgreementOf(elig)
	var deltas []float64
	for d := 0.0; d <= 0.605; d += 0.05 {
		deltas = append(deltas, math.Round(d*100)/100)
	}
	rep.Sensitivity = SensitivityCorridor(rep.LOODeltaQ.Full, deltas)
}
