package main

// RunAudit loads the three frozen inputs, recomputes the eligible field cohort,
// and emits the Manski bounds and bridge checks. It writes nothing.
func RunAudit(p Paths) (AuditReport, error) {
	rep := AuditReport{Classification: auditClass, FieldVerdicts: map[string]string{}}
	pyScan, err := loadFieldScan(p.FieldPy)
	if err != nil {
		return rep, err
	}
	goScan, err := loadFieldScan(p.FieldGo)
	if err != nil {
		return rep, err
	}
	con, err := loadConstructed(p.Constructed)
	if err != nil {
		return rep, err
	}
	for _, in := range []struct{ label, path string }{
		{labelPy, p.FieldPy}, {labelGo, p.FieldGo}, {labelCon, p.Constructed},
	} {
		h, err := sha256File(in.path)
		if err != nil {
			return rep, err
		}
		rep.Inputs = append(rep.Inputs, InputSHA{Path: in.label, SHA256: h})
	}
	pyRows := fieldRows("python", pyScan.Interventions)
	goRows := fieldRows("go", goScan.Interventions)
	elig := eligibleRows(append(append([]FieldRow{}, pyRows...), goRows...))
	rep.Validation = ValidateScans(pyScan, goScan, pyRows, goRows)
	rep.FieldVerdicts["python"] = pyScan.Summary.VerdictH1 + "/" + pyScan.Summary.VerdictH2
	rep.FieldVerdicts["go"] = goScan.Summary.VerdictH1 + "/" + goScan.Summary.VerdictH2

	cohorts := make([]Cohort, 0, len(elig))
	for _, r := range elig {
		cohorts = append(cohorts, Cohort{ID: r.ID(), Repo: r.Repo, Lang: r.Lang, K: r.K, Counts: r.Counts()})
	}
	pt, cons, per := PooledManski(cohorts, auditAlpha)
	plug := 0.0
	for _, c := range per {
		plug += c.PlugInATE
	}
	plug /= float64(len(per))
	rep.Manski = ManskiBlock{
		Alpha: auditAlpha, Eligible: len(elig),
		Eligibility:             ">=3 specific events in both 40-commit windows (recomputed from event lists)",
		Outcome:                 "Y=1{cost>=1}, T=1 after window; q_ty=P(T=t,Y=y) joint probabilities",
		PooledPoint:             pt,
		PooledPointWidth:        pt.Width(),
		PooledPointHasZero:      pt.Contains(0),
		PooledConservative:      cons,
		PooledConservativeWidth: cons.Width(),
		PooledPlugInATE:         plug,
		Cohorts:                 per,
	}
	attachBridge(&rep, elig, con)
	finalize(&rep)
	return rep, nil
}
