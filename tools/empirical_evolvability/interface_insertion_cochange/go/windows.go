package main

const windowSize = 40

func sigsEqual(a, b map[string]bool) bool {
	if len(a) != len(b) {
		return false
	}
	for k := range a {
		if !b[k] {
			return false
		}
	}
	return true
}

// windowEvents classifies the nearest W provider-modifying commits before or after iv.
func windowEvents(blobs *Blobs, hist []Commit, iv *Intervention, after bool) []Event {
	P := iv.Provider
	K := map[string]bool{}
	for _, x := range iv.Clients {
		K[x] = true
	}
	ifs := map[string]bool{}
	for _, x := range iv.Interfaces {
		ifs[x] = true
	}
	ctrl := iv.Control
	var rng []int
	if after {
		for j := iv.Index + 1; j < len(hist); j++ {
			rng = append(rng, j)
		}
	} else {
		for j := iv.Index - 1; j >= 0; j-- {
			rng = append(rng, j)
		}
	}
	ev := []Event{}
	for _, j := range rng {
		h := hist[j]
		ch, ok := h.Changes[P]
		if !ok || ch.Status != 'M' {
			continue
		}
		a := blobs.Info(ch.Old)
		b := blobs.Info(ch.New)
		contract := a == nil || b == nil || !sigsEqual(a.Sigs, b.Sigs)
		if !contract && after {
			for i := range ifs {
				if _, ok := h.Changes[i]; ok {
					contract = true
					break
				}
			}
		}
		cls := "specific"
		if contract {
			cls = "contract"
		}
		cost := 0
		for x := range K {
			if _, ok := h.Changes[x]; ok {
				cost++
			}
		}
		var ctrlRate *float64
		if len(ctrl) > 0 {
			c := 0
			for _, x := range ctrl {
				if _, ok := h.Changes[x]; ok {
					c++
				}
			}
			r := float64(c) / float64(len(ctrl))
			ctrlRate = &r
		}
		ev = append(ev, Event{Commit: h.Sha, Class: cls, Cost: cost, CtrlRate: ctrlRate})
		if len(ev) == windowSize {
			break
		}
	}
	return ev
}
