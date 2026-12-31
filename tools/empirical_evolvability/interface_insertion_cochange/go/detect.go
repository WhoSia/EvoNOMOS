package main

import (
	"sort"
	"strings"
)

const zero = "0000000000000000000000000000000000000000"

func classShapeKey(inf *FileInfo) (string, bool) {
	if inf == nil {
		return "", false
	}
	pairs := make([]string, 0, len(inf.Classes))
	for _, c := range inf.Classes {
		pairs = append(pairs, c.Name+sep+strings.Join(c.Bases, listSep))
	}
	sort.Strings(pairs)
	pairs = dedupe(pairs)
	ifs := make([]string, 0, len(inf.Ifaces))
	for k := range inf.Ifaces {
		ifs = append(ifs, k)
	}
	sort.Strings(ifs)
	return strings.Join(pairs, "\x1d") + "\x1c" + strings.Join(ifs, "\x1d"), true
}

func dedupe(xs []string) []string {
	out := xs[:0]
	for i, x := range xs {
		if i == 0 || x != xs[i-1] {
			out = append(out, x)
		}
	}
	return out
}

func isCandidate(blobs *Blobs, changes map[string]Change) bool {
	for path, ch := range changes {
		if !strings.HasSuffix(path, ".py") || isTest(path) || ch.New == zero {
			continue
		}
		aKey, aOK := "", false
		if ch.Old != zero {
			aKey, aOK = classShapeKey(blobs.Info(ch.Old))
		}
		bKey, bOK := classShapeKey(blobs.Info(ch.New))
		if bOK && (!aOK || aKey != bKey) {
			return true
		}
	}
	return false
}
