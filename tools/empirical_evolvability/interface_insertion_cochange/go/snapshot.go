package main

import "strings"

type treeFile struct {
	path string
	sha  string
}

type bind struct {
	tgt     string
	orig    string
	hasOrig bool
}

// Snapshot mirrors K1.snapshot: parsed files, importers and interface implementations.
type Snapshot struct {
	Info      map[string]*FileInfo
	Importers map[string]map[string]bool
	ImplOf    map[string]map[string]bool
}

func treeFiles(repo, rev string) []treeFile {
	out := git(repo, "ls-tree", "-r", rev)
	var files []treeFile
	for _, line := range strings.Split(out, "\n") {
		meta, path, ok := strings.Cut(line, "\t")
		if !ok || !strings.HasSuffix(path, ".py") {
			continue
		}
		f := strings.Fields(meta)
		files = append(files, treeFile{path: path, sha: f[2]})
	}
	return files
}

func firstNonEmpty(a, b string) string {
	if a != "" {
		return a
	}
	return b
}

func addImporter(m map[string]map[string]bool, tgt, path string) {
	if m[tgt] == nil {
		m[tgt] = map[string]bool{}
	}
	m[tgt][path] = true
}

func snapshot(repo string, blobs *Blobs, rev string) *Snapshot {
	files := treeFiles(repo, rev)
	mods := map[string]string{}
	info := map[string]*FileInfo{}
	order := make([]string, 0, len(files))
	for _, f := range files {
		m := modname(f.path)
		if _, ok := mods[m]; !ok {
			mods[m] = f.path
		}
		info[f.path] = blobs.Info(f.sha)
		order = append(order, f.path)
	}
	importers := map[string]map[string]bool{}
	resolved := map[string]map[string]bind{}
	for _, path := range order {
		inf := info[path]
		if inf == nil {
			continue
		}
		resolveImports(path, inf, mods, importers, resolved)
	}
	return &Snapshot{Info: info, Importers: importers, ImplOf: resolveImpl(info, order, resolved)}
}
