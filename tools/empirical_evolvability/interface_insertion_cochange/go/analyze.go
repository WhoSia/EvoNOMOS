package main

import "sort"

// analyze computes per-intervention stats, eligibility, pooled D and verdicts.
func analyze(ivs []*Intervention) *ordered {
	var elig, con []*Intervention
	for _, iv := range ivs {
		k := len(iv.Clients)
		bs, bc, nbs := rates(iv.Before, k, "specific")
		as, ac, nas := rates(iv.After, k, "specific")
		bk, _, nbk := rates(iv.Before, k, "contract")
		ak, _, nak := rates(iv.After, k, "contract")
		iv.Stats = &Stats{K: k, NBeforeSpecific: nbs, NAfterSpecific: nas,
			NBeforeContract: nbk, NAfterContract: nak, QBeforeSpecific: bs, QAfterSpecific: as,
			QBeforeContract: bk, QAfterContract: ak, CtrlBeforeSpecific: bc, CtrlAfterSpecific: ac}
		if nbs >= minSpec && nas >= minSpec {
			elig = append(elig, iv)
			if nbk >= 1 && nak >= 1 {
				con = append(con, iv)
			}
		}
	}
	s := newOrdered()
	s.set("interventions_found", len(ivs))
	s.set("eligible", len(elig))
	distinct := map[string]bool{}
	for _, iv := range elig {
		distinct[iv.Commit] = true
	}
	s.set("eligible_distinct_commits", len(distinct))
	s.set("with_contract_both", len(con))
	if len(elig) < minCohort {
		s.set("verdict_H1", "INSUFFICIENT_COHORT")
		s.set("verdict_H2", "INSUFFICIENT_COHORT")
		return s
	}
	dSpec := make([]float64, 0, len(elig))
	var dCtrl []float64
	for _, iv := range elig {
		dSpec = append(dSpec, *iv.Stats.QAfterSpecific-*iv.Stats.QBeforeSpecific)
		if iv.Stats.CtrlAfterSpecific != nil && iv.Stats.CtrlBeforeSpecific != nil {
			dCtrl = append(dCtrl, *iv.Stats.CtrlAfterSpecific-*iv.Stats.CtrlBeforeSpecific)
		}
	}
	D := meanFloats(dSpec)
	ci := bootCI(dSpec, seedBase)
	s.set("D_spec", D)
	s.set("D_spec_boot95", ci)
	dCtrlMean := meanPtr(dCtrl)
	s.set("D_ctrl", dCtrlMean)
	s.set("D_ctrl_boot95", bootCI(dCtrl, seedBase+1))
	s.set("verdict_H1", verdictH1(ci))
	s.set("H1_trend_confounded", dCtrlMean != nil && *dCtrlMean <= D)
	var Dc *float64
	if len(con) > 0 {
		dCon := make([]float64, 0, len(con))
		for _, iv := range con {
			dCon = append(dCon, *iv.Stats.QAfterContract-*iv.Stats.QBeforeContract)
		}
		v := meanFloats(dCon)
		Dc = &v
		cc := bootCI(dCon, seedBase+2)
		s.set("D_con", v)
		s.set("D_con_boot95", cc)
		s.set("verdict_H2", verdictH2(v, cc))
	} else {
		s.set("verdict_H2", "INSUFFICIENT_COHORT")
	}
	ks := make([]int, 0, len(elig))
	for _, iv := range elig {
		ks = append(ks, iv.Stats.K)
	}
	sort.Ints(ks)
	kmed := ks[len(ks)/2]
	s.set("median_k", kmed)
	s.set("closure_threshold_1_over_k_plus_1", 1.0/float64(kmed+1))
	var h3 any
	if Dc != nil && *Dc >= 0 && D < 0 {
		h3 = *Dc / (*Dc - D)
	}
	s.set("H3_r_star_exploratory", h3)
	return s
}
