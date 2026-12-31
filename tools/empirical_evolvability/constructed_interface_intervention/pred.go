package main

import (
	"fmt"
	"math"
)

func summarize(cells []cellOut) (map[string][]cellOut, map[string]compSummary) {
	byComp := map[string][]cellOut{}
	for _, c := range cells {
		byComp[c.Comp] = append(byComp[c.Comp], c)
	}
	summary := map[string]compSummary{}
	for _, comp := range compOrder {
		s := compSummary{FirstMeanNeg: map[string]string{}, FirstCredited: map[string]string{}}
		maxDev := 0.0
		for _, c := range byComp[comp] {
			if c.Edit.Credited {
				s.CreditedEdit++
			}
			if c.Decls.Credited {
				s.CreditedDecls++
			}
			if c.Tokens.Credited {
				s.CreditedTokens++
			}
			if d := math.Abs(c.Edit.Mean - c.Analytic); d > maxDev {
				maxDev = d
			}
			key := fmt.Sprintf("%d,%d", c.K, c.M)
			rk := fmt.Sprintf("%.1f", c.R)
			if c.Edit.Mean < 0 {
				if _, ok := s.FirstMeanNeg[key]; !ok {
					s.FirstMeanNeg[key] = rk
				}
			}
			if c.Edit.Credited {
				if _, ok := s.FirstCredited[key]; !ok {
					s.FirstCredited[key] = rk
				}
			}
		}
		s.MaxAbsDevEdit = round4(maxDev)
		summary[comp] = s
	}
	return byComp, summary
}
