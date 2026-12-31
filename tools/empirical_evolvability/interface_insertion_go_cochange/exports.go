package main

import (
	"sort"
	"strings"
)

// exportsAt is the sorted exported signature set of package dir at rev.
func exportsAt(repo string, blobs *Blobs, rev, dir string, cache map[string][]string) []string {
	key := rev + "\x00" + dir
	if v, ok := cache[key]; ok {
		return v
	}
	out, err := git(repo, "ls-tree", "-r", rev, "--", dir)
	var sigs []string
	if err == nil {
		for _, line := range strings.Split(out, "\n") {
			meta, path, ok := strings.Cut(line, "\t")
			if !ok || !isGoSource(path) || pkgDir(path) != dir {
				continue
			}
			f := strings.Fields(meta)
			if len(f) < 3 || f[1] != "blob" {
				continue
			}
			if fi := blobs.Info(f[2]); fi != nil {
				sigs = append(sigs, fi.Exports...)
			}
		}
	}
	sort.Strings(sigs)
	cache[key] = sigs
	return sigs
}

func sameStrings(a, b []string) bool {
	if len(a) != len(b) {
		return false
	}
	for i := range a {
		if a[i] != b[i] {
			return false
		}
	}
	return true
}
