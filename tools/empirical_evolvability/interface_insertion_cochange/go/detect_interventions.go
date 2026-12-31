package main

import "sort"

func interventions(repo string, blobs *Blobs, hist []Commit) []*Intervention {
	found := []*Intervention{}
	for idx, h := range hist {
		if !isCandidate(blobs, h.Changes) {
			continue
		}
		snapP := snapshot(repo, blobs, h.Parent)
		snapC := snapshot(repo, blobs, h.Sha)
		keys := make([]string, 0, len(snapC.ImplOf))
		for P := range snapC.ImplOf {
			keys = append(keys, P)
		}
		sort.Strings(keys)
		for _, P := range keys {
			if isTest(P) || len(snapP.ImplOf[P]) > 0 || snapP.Info[P] == nil {
				continue
			}
			ifs := []string{}
			ifSet := map[string]bool{}
			for i := range snapC.ImplOf[P] {
				if i != P {
					ifs = append(ifs, i)
					ifSet[i] = true
				}
			}
			sort.Strings(ifs)
			if len(ifs) == 0 {
				continue
			}
			K := []string{}
			for x := range snapP.Importers[P] {
				if !isTest(x) && !ifSet[x] {
					K = append(K, x)
				}
			}
			sort.Strings(K)
			if len(K) == 0 {
				continue
			}
			kSet := map[string]bool{}
			for _, x := range K {
				kSet[x] = true
			}
			ctrl := []string{}
			for x := range snapP.Info {
				if !isTest(x) && x != P && !kSet[x] && !ifSet[x] {
					ctrl = append(ctrl, x)
				}
			}
			sort.Strings(ctrl)
			found = append(found, &Intervention{Commit: h.Sha, Index: idx, Provider: P,
				Interfaces: ifs, Clients: K, Control: ctrl})
		}
	}
	return found
}
