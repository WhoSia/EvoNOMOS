package main

import "fmt"

// BuildChecks evaluates the pre-registered decision-rule items from the report.
func BuildChecks(rep *AuditReport) []Check {
	var cs []Check
	add := func(name string, pass bool, detail string) {
		cs = append(cs, Check{Name: name, Pass: pass, Detail: detail})
	}
	kSup, rSup := rep.Support[0], rep.Support[1]
	smdK, smdR := rep.SMD[0], rep.SMD[1]
	add("common_support_k", kSup.AllIn, fmt.Sprintf("%d/%d eligible cohorts have k in constructed grid %v",
		kSup.InSupport, kSup.Total, kSup.Constructed))
	add("common_support_r", rSup.AllIn, fmt.Sprintf("%d/%d r_hat in constructed r hull %v",
		rSup.InSupport, rSup.Total, rSup.Constructed))
	add("smd_k_balanced", smdK.Balanced, fmt.Sprintf("SMD=%.3f (constructed mean %.3f sd %.3f vs field mean %.3f sd %.3f); balanced iff |SMD|<=0.25",
		smdK.SMD, smdK.MeanConstructed, smdK.SDConstructed, smdK.MeanField, smdK.SDField))
	add("smd_r_balanced", smdR.Balanced, fmt.Sprintf("SMD=%.3f (constructed mean %.3f sd %.3f vs field mean %.3f sd %.3f); balanced iff |SMD|<=0.25",
		smdR.SMD, smdR.MeanConstructed, smdR.SDConstructed, smdR.MeanField, smdR.SDField))
	add("loo_delta_q_sign_stable", rep.LOODeltaQ.SignStable, fmt.Sprintf("full %.4f, LOO mean range [%.4f, %.4f]",
		rep.LOODeltaQ.Full, rep.LOODeltaQ.MinMean, rep.LOODeltaQ.MaxMean))
	add("loo_binary_sign_stable", rep.LOOBinary.SignStable, fmt.Sprintf("full %.4f, LOO mean range [%.4f, %.4f]",
		rep.LOOBinary.Full, rep.LOOBinary.MinMean, rep.LOOBinary.MaxMean))
	add("pooled_manski_excludes_zero", !rep.Manski.PooledPointHasZero, fmt.Sprintf("pooled point [%.4f, %.4f] width %.4f",
		rep.Manski.PooledPoint.L, rep.Manski.PooledPoint.U, rep.Manski.PooledPointWidth))
	return cs
}
