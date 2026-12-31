package main

import "sort"

// analyze applies the frozen eligibility, pooling and verdict rules.
func analyze(ivs []*Intervention) map[string]any {
	var elig, con []*Intervention
	for _, iv := range ivs {
		k := len(iv.Clients)
		bs, bc, nbs := rates(iv.Before, k, "specific")
		as, ac, nas := rates(iv.After, k, "specific")
		bk, _, nbk := rates(iv.Before, k, "contract")
		ak, _, nak := rates(iv.After, k, "contract")
		iv.Stats = map[string]any{
			"k": k, "n_before_specific": nbs, "n_after_specific": nas,
			"n_before_contract": nbk, "n_after_contract": nak,
			"q_before_specific": bs, "q_after_specific": as,
			"q_before_contract": bk, "q_after_contract": ak,
			"ctrl_before_specific": bc, "ctrl_after_specific": ac,
		}
		if nbs >= minSpec && nas >= minSpec {
			elig = append(elig, iv)
			if nbk >= 1 && nak >= 1 {
				con = append(con, iv)
			}
		}
	}
	commits := map[string]bool{}
	for _, iv := range elig {
		commits[iv.Commit] = true
	}
	s := map[string]any{"interventions_found": len(ivs), "eligible": len(elig),
		"eligible_distinct_commits": len(commits), "with_contract_both": len(con)}
	if len(elig) < minCohort {
		s["verdict_H1"] = "INSUFFICIENT_COHORT"
		s["verdict_H2"] = "INSUFFICIENT_COHORT"
		return s
	}
	var dSpec, dCtrl []float64
	for _, iv := range elig {
		dSpec = append(dSpec, *stat(iv, "q_after_specific")-*stat(iv, "q_before_specific"))
		if a, b := stat(iv, "ctrl_after_specific"), stat(iv, "ctrl_before_specific"); a != nil && b != nil {
			dCtrl = append(dCtrl, *a-*b)
		}
	}
	d := mean(dSpec)
	ci := bootCI(dSpec, seed)
	s["D_spec"], s["D_spec_boot95"] = d, ci
	s["verdict_H1"] = "INCONCLUSIVE"
	if *ci[1] < 0 {
		s["verdict_H1"] = "PASS"
	} else if *ci[0] >= 0 {
		s["verdict_H1"] = "FALSIFIED"
	}
	if len(dCtrl) > 0 {
		dc := mean(dCtrl)
		cci := bootCI(dCtrl, seed+1)
		s["D_ctrl"], s["D_ctrl_boot95"] = dc, cci
		s["H1_trend_confounded"] = dc <= d
	} else {
		s["D_ctrl"], s["D_ctrl_boot95"] = nil, []*float64{nil, nil}
		s["H1_trend_confounded"] = false
	}
	if len(con) > 0 {
		var dCon []float64
		for _, iv := range con {
			dCon = append(dCon, *stat(iv, "q_after_contract")-*stat(iv, "q_before_contract"))
		}
		dc := mean(dCon)
		cc := bootCI(dCon, seed+2)
		s["D_con"], s["D_con_boot95"] = dc, cc
		s["verdict_H2"] = "INCONCLUSIVE"
		if dc >= 0 && *cc[1] > 0 {
			s["verdict_H2"] = "PASS"
		} else if *cc[1] < 0 {
			s["verdict_H2"] = "FALSIFIED"
		}
	} else {
		s["verdict_H2"] = "INSUFFICIENT_COHORT"
	}
	ks := make([]int, 0, len(elig))
	for _, iv := range elig {
		ks = append(ks, len(iv.Clients))
	}
	sort.Ints(ks)
	kmed := ks[len(ks)/2]
	s["median_k"] = kmed
	s["closure_threshold_1_over_k_plus_1"] = 1 / float64(kmed+1)
	var h3 any
	if dc, ok := s["D_con"].(float64); ok && dc >= 0 && d < 0 {
		h3 = dc / (dc - d)
	}
	s["H3_r_star_exploratory"] = h3
	return s
}
