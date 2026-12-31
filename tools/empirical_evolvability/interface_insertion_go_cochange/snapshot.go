package main

import (
	"regexp"
	"strings"
)

// PkgShape merges the declaration shapes of every non-test Go file in one directory.
type PkgShape struct {
	Ifaces  map[string]map[string]string
	Types   map[string]map[string]string
	Exports []string
	Imports map[string]bool // resolved directories imported
}

// Snapshot is the package-level model of a repository at one revision.
type Snapshot struct {
	Shapes    map[string]*PkgShape
	ImplOf    map[string]map[string]bool // provider dir -> "interfacedir|ifacename"
	Importers map[string]map[string]bool // provider dir -> importing dirs
}

// TreeFiles maps non-test Go source paths to blob shas at rev.
func TreeFiles(repo, rev string) (map[string]string, error) {
	out, err := git(repo, "ls-tree", "-r", rev)
	if err != nil {
		return nil, err
	}
	files := map[string]string{}
	for _, line := range strings.Split(out, "\n") {
		meta, path, ok := strings.Cut(line, "\t")
		if !ok || !isGoSource(path) {
			continue
		}
		f := strings.Fields(meta)
		if len(f) >= 3 && f[1] == "blob" {
			files[path] = f[2]
		}
	}
	return files, nil
}

var majorSuffix = regexp.MustCompile(`^v[0-9]+$`)

// resolveImport maps a repository-local import path to a package directory.
func resolveImport(imp, base string, dirs map[string]*PkgShape) string {
	if imp == base {
		return "."
	}
	if !strings.HasPrefix(imp, base+"/") {
		return ""
	}
	rest := imp[len(base)+1:]
	if _, ok := dirs[rest]; ok {
		return rest
	}
	if i := strings.Index(rest, "/"); i > 0 && majorSuffix.MatchString(rest[:i]) {
		if tail := rest[i+1:]; dirs[tail] != nil {
			return tail
		}
	}
	return ""
}

// satisfies reports whether a provider method set covers every interface method.
func satisfies(have, want map[string]string) bool {
	if len(want) == 0 {
		return false
	}
	for name, sig := range want {
		if h, ok := have[name]; !ok || h != sig {
			return false
		}
	}
	return true
}
