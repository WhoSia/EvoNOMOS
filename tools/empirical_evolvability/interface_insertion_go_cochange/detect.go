package main

import (
	"sort"
	"strings"
)

const zeroSha = "0000000000000000000000000000000000000000"

// isCandidate reports whether any changed file's declaration shape differs.
func isCandidate(blobs *Blobs, c *Commit) bool {
	for _, ch := range c.Changes {
		var oldFi, newFi *FileInfo
		if ch.Old != zeroSha {
			oldFi = blobs.Info(ch.Old)
		}
		if ch.New != zeroSha {
			newFi = blobs.Info(ch.New)
		}
		if shapeKey(oldFi) != shapeKey(newFi) {
			return true
		}
	}
	return false
}

func sortedKeys[V any](m map[string]V) []string {
	out := make([]string, 0, len(m))
	for k := range m {
		out = append(out, k)
	}
	sort.Strings(out)
	return out
}

// Detect scans the history for interface-insertion interventions.
func Detect(repo, name, base string, blobs *Blobs, hist []Commit) ([]*Intervention, error) {
	var out []*Intervention
	for i := range hist {
		c := &hist[i]
		if !isCandidate(blobs, c) {
			continue
		}
		snapP, err := SnapshotAt(repo, blobs, base, c.Parent)
		if err != nil {
			return nil, err
		}
		snapC, err := SnapshotAt(repo, blobs, base, c.Sha)
		if err != nil {
			return nil, err
		}
		for _, P := range sortedKeys(snapC.ImplOf) {
			if len(snapP.ImplOf[P]) > 0 || snapP.Shapes[P] == nil {
				continue
			}
			ifaces := sortedKeys(snapC.ImplOf[P])
			ifaceDirs := map[string]bool{}
			for _, key := range ifaces {
				ifaceDirs[strings.SplitN(key, "|", 2)[0]] = true
			}
			var clients, control []string
			for d := range snapP.Importers[P] {
				if !ifaceDirs[d] {
					clients = append(clients, d)
				}
			}
			sort.Strings(clients)
			if len(clients) == 0 {
				continue
			}
			clientSet := map[string]bool{}
			for _, d := range clients {
				clientSet[d] = true
			}
			for d := range snapP.Shapes {
				if d != P && !ifaceDirs[d] && !clientSet[d] {
					control = append(control, d)
				}
			}
			sort.Strings(control)
			out = append(out, &Intervention{Repo: name, Commit: c.Sha, Index: i, Provider: P,
				Interfaces: ifaces, IfaceDirs: sortedKeys(ifaceDirs), Clients: clients, Control: control})
		}
	}
	return out, nil
}
