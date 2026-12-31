package main

const (
	window    = 40
	minSpec   = 3
	minCohort = 5
	bootN     = 2000
	seed      = int64(20261231)
)

// FillWindows classifies the 40 nearest provider-modifying commits on each side.
func FillWindows(repo string, blobs *Blobs, hist []Commit, iv *Intervention) {
	provider := iv.Provider
	clients := map[string]bool{}
	for _, d := range iv.Clients {
		clients[d] = true
	}
	ifaceDirs := map[string]bool{}
	for _, d := range iv.IfaceDirs {
		ifaceDirs[d] = true
	}
	cache := map[string][]string{}
	classify := func(i int, after bool) Event {
		c := hist[i]
		contract := !sameStrings(exportsAt(repo, blobs, c.Parent, provider, cache),
			exportsAt(repo, blobs, c.Sha, provider, cache))
		if after {
			for d := range ifaceDirs {
				if c.Dirs[d] {
					contract = true
				}
			}
		}
		cost := 0
		for d := range clients {
			if c.Dirs[d] {
				cost++
			}
		}
		var rate *float64
		if len(iv.Control) > 0 {
			n := 0
			for _, d := range iv.Control {
				if c.Dirs[d] {
					n++
				}
			}
			r := float64(n) / float64(len(iv.Control))
			rate = &r
		}
		class := "specific"
		if contract {
			class = "contract"
		}
		return Event{Commit: c.Sha, Class: class, Cost: cost, CtrlRate: rate}
	}
	for j := iv.Index - 1; j >= 0 && len(iv.Before) < window; j-- {
		if hist[j].Dirs[provider] {
			iv.Before = append(iv.Before, classify(j, false))
		}
	}
	for j := iv.Index + 1; j < len(hist) && len(iv.After) < window; j++ {
		if hist[j].Dirs[provider] {
			iv.After = append(iv.After, classify(j, true))
		}
	}
	iv.ControlSize = len(iv.Control)
	iv.Control = nil
}
