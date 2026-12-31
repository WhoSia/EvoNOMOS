package main

func newClassAccs() map[string]*classAcc {
	m := map[string]*classAcc{}
	for _, a := range arms {
		m[a] = &classAcc{}
	}
	return m
}

// runOneCell replays the paired workloads of one (k, m, r) cell for every arm and records, per
// comparison, the per-replicate mean paired differences plus event-level prediction checks.
func runOneCell(cache costCache, k, m int, r float64) ([]cellOut, []armSpecOut, checkFlags) {
	var flags checkFlags
	repMean := map[string]*vecSet{}
	specDiff := map[string]*classAcc{}
	conDiff := map[string]*classAcc{}
	for _, c := range compOrder {
		repMean[c] = &vecSet{}
		specDiff[c] = &classAcc{}
		conDiff[c] = &classAcc{}
	}
	armSpec := newClassAccs()
	armCon := newClassAccs()
	for rep := 0; rep < replicates; rep++ {
		evs := genEvents(replicateSeed(k, m, r, rep), m, r)
		st := map[string]state{}
		for _, a := range arms {
			st[a] = initialState(m)
		}
		acc := map[string]*triple{}
		for _, c := range compOrder {
			acc[c] = &triple{}
		}
		for _, ev := range evs {
			flags.Events++
			cs := map[string]cost{}
			for _, a := range arms {
				cs[a] = costOf(cache, a, k, m, st[a], ev)
			}
			flags.checkEvent(cs, k, m, ev.kind)
			flags.binEvent(cs, arms, ev.kind, armSpec, armCon)
			for _, c := range compOrder {
				x, y := compPairs[c][0], compPairs[c][1]
				de := float64(cs[x].Files - cs[y].Files)
				dd := float64(cs[x].Decls - cs[y].Decls)
				dt := float64(cs[x].Tokens - cs[y].Tokens)
				acc[c].e += de
				acc[c].d += dd
				acc[c].t += dt
				binDiff(specDiff[c], conDiff[c], ev.kind, de, dt)
			}
			for _, a := range arms {
				s := st[a]
				apply(&s, ev)
				st[a] = s
			}
		}
		for _, c := range compOrder {
			repMean[c].edit = append(repMean[c].edit, acc[c].e/eventsPer)
			repMean[c].decls = append(repMean[c].decls, acc[c].d/eventsPer)
			repMean[c].tokens = append(repMean[c].tokens, acc[c].t/eventsPer)
		}
	}
	return assembleCell(repMean, specDiff, conDiff, k, m, r), assembleArms(armSpec, armCon, k, m, r), flags
}
