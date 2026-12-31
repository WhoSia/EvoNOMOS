package main

import "sort"

// SnapshotAt builds the package shapes, interface satisfaction and direct
// importers of one repository revision.
func SnapshotAt(repo string, blobs *Blobs, base, rev string) (*Snapshot, error) {
	files, err := TreeFiles(repo, rev)
	if err != nil {
		return nil, err
	}
	shapes := map[string]*PkgShape{}
	infos := map[string]*FileInfo{}
	for path, sha := range files {
		fi := blobs.Info(sha)
		if fi == nil {
			continue
		}
		infos[path] = fi
		dir := pkgDir(path)
		ps := shapes[dir]
		if ps == nil {
			ps = &PkgShape{Ifaces: map[string]map[string]string{}, Types: map[string]map[string]string{}}
			shapes[dir] = ps
		}
		for name, methods := range fi.Ifaces {
			ps.Ifaces[name] = methods
		}
		for name := range fi.Types {
			if ps.Types[name] == nil {
				ps.Types[name] = map[string]string{}
			}
		}
		for recv, methods := range fi.Methods {
			if ps.Types[recv] == nil {
				ps.Types[recv] = map[string]string{}
			}
			for name, sig := range methods {
				ps.Types[recv][name] = sig
			}
		}
		ps.Exports = append(ps.Exports, fi.Exports...)
	}
	for _, ps := range shapes {
		sort.Strings(ps.Exports)
		ps.Imports = map[string]bool{}
	}
	for path, fi := range infos {
		dir := pkgDir(path)
		for _, imp := range fi.Imports {
			if t := resolveImport(imp, base, shapes); t != "" && t != dir {
				shapes[dir].Imports[t] = true
			}
		}
	}
	importers := map[string]map[string]bool{}
	for dir, ps := range shapes {
		for t := range ps.Imports {
			if importers[t] == nil {
				importers[t] = map[string]bool{}
			}
			importers[t][dir] = true
		}
	}
	return &Snapshot{Shapes: shapes, ImplOf: satisfaction(shapes), Importers: importers}, nil
}

// satisfaction lists every interface from another package that some provider
// type of a package satisfies (syntactic method-set containment).
func satisfaction(shapes map[string]*PkgShape) map[string]map[string]bool {
	type ifaceRef struct {
		dir, name string
		methods   map[string]string
	}
	var ifaces []ifaceRef
	for dir, ps := range shapes {
		for name, methods := range ps.Ifaces {
			ifaces = append(ifaces, ifaceRef{dir, name, methods})
		}
	}
	impl := map[string]map[string]bool{}
	for dir, ps := range shapes {
		for _, methods := range ps.Types {
			if len(methods) == 0 {
				continue
			}
			for _, ir := range ifaces {
				if ir.dir == dir || !satisfies(methods, ir.methods) {
					continue
				}
				if impl[dir] == nil {
					impl[dir] = map[string]bool{}
				}
				impl[dir][ir.dir+"|"+ir.name] = true
			}
		}
	}
	return impl
}
