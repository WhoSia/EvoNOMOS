package main

import (
	"fmt"
	"math"
)

func evaluate(cells []cellOut, armCosts []armSpecOut, flags checkFlags, beh behaviorOut) (map[string]bool, []string, map[string]compSummary, map[string]map[string]closureResult, map[string]map[string]int) {
	failures := []string{}
	preds := map[string]bool{}
	byComp, summary := summarize(cells)
	closure, foot, closureOK := closureAndFootprint()

	preds["P1_behavior"] = beh.OK
	if !beh.OK {
		failures = append(failures, fmt.Sprintf("P1 behavior: %v", beh.Detail))
	}
	preds["P2_closure"] = closureOK
	if !closureOK {
		failures = append(failures, "P2 closure invariants: see closure table")
	}
	preds["P3_edit_counts"] = flags.EditCountMismatch == 0
	if flags.EditCountMismatch != 0 {
		failures = append(failures, fmt.Sprintf("P3 edit counts: %d of %d events differ", flags.EditCountMismatch, flags.Events))
	}

	p4 := flags.PlaceboViolations == 0 && flags.DeclEqEditViolation == 0
	for _, c := range cells {
		if math.Abs(c.Edit.Mean-c.Analytic) > 1.0 {
			p4 = false
			failures = append(failures, fmt.Sprintf("P4 identity %s k=%d m=%d r=%.1f mean=%.2f analytic=%.2f", c.Comp, c.K, c.M, c.R, c.Edit.Mean, c.Analytic))
		}
	}
	if flags.PlaceboViolations != 0 {
		failures = append(failures, fmt.Sprintf("P4 placebo non-null events: %d", flags.PlaceboViolations))
	}
	if flags.DeclEqEditViolation != 0 {
		failures = append(failures, fmt.Sprintf("P4 decl!=edit events: %d", flags.DeclEqEditViolation))
	}
	preds["P4_paired_identity"] = p4

	preds["P5_dip_threshold"] = thresholdsHold(summary["dip-concrete"])
	if !preds["P5_dip_threshold"] {
		failures = append(failures, fmt.Sprintf("P5 dip threshold: %v", summary["dip-concrete"].FirstMeanNeg))
	}

	p6 := overThresholdsHold(summary["over-concrete"])
	for _, c := range byComp["over-dip"] {
		an := (1 - c.R) * float64(c.K)
		if math.Abs(c.Edit.Mean-an) > 1.0 {
			p6 = false
			failures = append(failures, fmt.Sprintf("P6 over-dip identity k=%d m=%d r=%.1f mean=%.2f analytic=%.2f", c.K, c.M, c.R, c.Edit.Mean, an))
		}
		if c.R < 1.0 && c.Edit.Credited {
			p6 = false
			failures = append(failures, fmt.Sprintf("P6 over credited vs dip k=%d m=%d r=%.1f", c.K, c.M, c.R))
		}
		if c.R == 1.0 && c.Edit.Mean != 0 {
			p6 = false
			failures = append(failures, fmt.Sprintf("P6 over-dip at r=1 k=%d m=%d mean=%.4f", c.K, c.M, c.Edit.Mean))
		}
	}
	if !p6 {
		failures = append(failures, fmt.Sprintf("P6 over threshold: %v", summary["over-concrete"].FirstMeanNeg))
	}
	preds["P6_over_dominance"] = p6

	pl := summary["placebo-concrete"]
	p7 := pl.CreditedEdit == 0 && pl.CreditedDecls == 0 && pl.CreditedTokens == 0 && flags.PlaceboViolations == 0
	if !p7 {
		failures = append(failures, fmt.Sprintf("P7 placebo credited edit/decls/tokens = %d/%d/%d", pl.CreditedEdit, pl.CreditedDecls, pl.CreditedTokens))
	}
	preds["P7_placebo_null"] = p7

	p8 := true
	groups := map[string]map[string]float64{}
	for _, ac := range armCosts {
		if ac.R == 0 {
			continue
		}
		key := fmt.Sprintf("%d,%d,%.1f", ac.K, ac.M, ac.R)
		if groups[key] == nil {
			groups[key] = map[string]float64{}
		}
		if ac.SpecTok == nil {
			p8 = false
			failures = append(failures, "P8 missing specific token mean "+key)
			continue
		}
		groups[key][ac.Arm] = *ac.SpecTok
	}
	for key, v := range groups {
		if !(v[armDip] == v[armOver] && v[armOver] < v[armConcrete] && v[armConcrete] < v[armPlacebo]) {
			p8 = false
			failures = append(failures, fmt.Sprintf("P8 token order %s: dip %.2f over %.2f concrete %.2f placebo %.2f", key, v[armDip], v[armOver], v[armConcrete], v[armPlacebo]))
		}
	}
	preds["P8_token_order"] = p8
	return preds, failures, summary, closure, foot
}
