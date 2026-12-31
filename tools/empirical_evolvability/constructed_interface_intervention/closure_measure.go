package main

func measureClosure(files map[string]string, k, m int) closureResult {
	g := fixtureImports(files)
	edges := 0
	for _, v := range g {
		edges += len(v)
	}
	seeds := make([]string, 0, m+1)
	localSum := 0
	for i := 0; i < m; i++ {
		p := provPkg(i)
		seeds = append(seeds, p)
		localSum += closureSize(g, []string{p})
	}
	if _, ok := g["contract"]; ok {
		seeds = append(seeds, "contract")
	}
	mods := map[string]bool{}
	for p := range files {
		mods[moduleOf(p)] = true
	}
	return closureResult{
		Local:   float64(localSum) / float64(m),
		Global:  closureSize(g, seeds),
		Edges:   edges,
		Modules: len(mods),
	}
}

func expectedClosure(arm string, k, m int) (float64, int) {
	switch arm {
	case armConcrete, armPlacebo:
		return float64(k + 2), k + m + 1
	case armDip:
		return 2, k + m + 2
	default:
		return 2, 2*k + m + 2
	}
}

// footprint counts files differing between the concrete initial snapshot and an arm's initial snapshot.
func footprint(arm string, k, m int) map[string]int {
	base := render(armConcrete, k, m, initialState(m))
	files := render(arm, k, m, initialState(m))
	out := map[string]int{"files": len(files), "changed": 0}
	for path, src := range files {
		if b, ok := base[path]; !ok || b != src {
			out["changed"]++
		}
	}
	return out
}
