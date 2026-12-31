package main

import "strings"

// resolveImports builds importers and the local name table for one module.
func resolveImports(path string, inf *FileInfo, mods map[string]string,
	importers map[string]map[string]bool, resolved map[string]map[string]bind) {
	cur := modname(path)
	pkg := strings.HasSuffix(path, "__init__.py")
	local := map[string]bind{}
	for _, imp := range inf.Imports {
		name := firstNonEmpty(imp.Asname, imp.Name)
		if imp.Kind == "import" {
			if tgt, ok := mods[imp.Name]; ok && tgt != path {
				addImporter(importers, tgt, path)
				local[name] = bind{tgt: tgt}
			}
			continue
		}
		base := absolute(cur, pkg, imp.Module, imp.Level)
		subKey := imp.Name
		if base != "" {
			subKey = base + "." + imp.Name
		}
		if sub, ok := mods[subKey]; ok && sub != path {
			addImporter(importers, sub, path)
			local[name] = bind{tgt: sub}
		} else if bpath, ok := mods[base]; ok && bpath != path {
			addImporter(importers, bpath, path)
			local[name] = bind{tgt: bpath, orig: imp.Name, hasOrig: true}
		}
	}
	resolved[path] = local
}
