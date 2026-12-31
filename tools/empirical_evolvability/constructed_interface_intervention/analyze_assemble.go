package main

import (
	"fmt"
	"math/rand"
)

func assembleCell(repMean map[string]*vecSet, specDiff, conDiff map[string]*classAcc, k, m int, r float64) []cellOut {
	out := make([]cellOut, 0, len(compOrder))
	for _, c := range compOrder {
		rng := rand.New(rand.NewSource(fnvSeed(fmt.Sprintf("boot|%s|%d|%d|%.1f", c, k, m, r))))
		cell := cellOut{
			Comp:     c,
			K:        k,
			M:        m,
			R:        r,
			Analytic: round4(analyticEdit(c, k, r)),
			Edit:     bootCI(repMean[c].edit, rng),
			Decls:    bootCI(repMean[c].decls, rng),
			Tokens:   bootCI(repMean[c].tokens, rng),
			SpecN:    specDiff[c].n,
			ConN:     conDiff[c].n,
			SpecEdit: opt(specDiff[c].edit, specDiff[c].n),
			ConEdit:  opt(conDiff[c].edit, conDiff[c].n),
			SpecTok:  opt(specDiff[c].tok, specDiff[c].n),
			ConTok:   opt(conDiff[c].tok, conDiff[c].n),
		}
		out = append(out, cell)
	}
	return out
}

func assembleArms(armSpec, armCon map[string]*classAcc, k, m int, r float64) []armSpecOut {
	out := make([]armSpecOut, 0, len(arms))
	for _, a := range arms {
		out = append(out, armSpecOut{
			Arm:      a,
			K:        k,
			M:        m,
			R:        r,
			SpecEdit: opt(armSpec[a].edit, armSpec[a].n),
			ConEdit:  opt(armCon[a].edit, armCon[a].n),
			SpecTok:  opt(armSpec[a].tok, armSpec[a].n),
			ConTok:   opt(armCon[a].tok, armCon[a].n),
		})
	}
	return out
}
