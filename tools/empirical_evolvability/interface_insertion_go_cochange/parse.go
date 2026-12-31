package main

import (
	"encoding/json"
	"go/ast"
	"go/parser"
	"go/token"
	"sort"
	"strings"
)

// ParseGo extracts the syntactic declaration shape of one Go source file.
func ParseGo(data []byte) *FileInfo {
	fset := token.NewFileSet()
	file, err := parser.ParseFile(fset, "x.go", data, parser.SkipObjectResolution)
	if err != nil {
		return nil
	}
	fi := &FileInfo{Ifaces: map[string]map[string]string{}, Types: map[string]bool{},
		Methods: map[string]map[string]string{}}
	exports := map[string]bool{}
	for _, imp := range file.Imports {
		fi.Imports = append(fi.Imports, strings.Trim(imp.Path.Value, `"`))
	}
	for _, decl := range file.Decls {
		switch d := decl.(type) {
		case *ast.FuncDecl:
			if !d.Name.IsExported() {
				continue
			}
			if d.Recv == nil || len(d.Recv.List) == 0 {
				exports["func "+d.Name.Name+funcSig(d.Type)] = true
				continue
			}
			recv := recvName(d.Recv.List[0].Type)
			if recv == "" {
				continue
			}
			sig := funcSig(d.Type)
			exports["method "+recv+"."+d.Name.Name+sig] = true
			if fi.Methods[recv] == nil {
				fi.Methods[recv] = map[string]string{}
			}
			fi.Methods[recv][d.Name.Name] = sig
		case *ast.GenDecl:
			if d.Tok != token.TYPE {
				continue
			}
			for _, spec := range d.Specs {
				ts, ok := spec.(*ast.TypeSpec)
				if !ok {
					continue
				}
				name := ts.Name.Name
				if ts.TypeParams == nil {
					if it, ok := ts.Type.(*ast.InterfaceType); ok {
						if methods, resolved := ifaceMethods(it); resolved {
							fi.Ifaces[name] = methods
						}
					} else {
						fi.Types[name] = true
					}
				}
				if ts.Name.IsExported() {
					kind := "other"
					switch ts.Type.(type) {
					case *ast.InterfaceType:
						kind = "interface"
					case *ast.StructType:
						kind = "struct"
					}
					exports["type "+name+" "+kind] = true
				}
			}
		}
	}
	for sig := range exports {
		fi.Exports = append(fi.Exports, sig)
	}
	sort.Strings(fi.Exports)
	return fi
}

// shapeKey is a canonical serialisation of the declaration shape used to skip
// commits that leave a file's declarations unchanged.
func shapeKey(fi *FileInfo) string {
	if fi == nil {
		return ""
	}
	b, _ := json.Marshal(struct {
		I map[string]map[string]string
		T map[string]bool
		M map[string]map[string]string
		E []string
	}{fi.Ifaces, fi.Types, fi.Methods, fi.Exports})
	return string(b)
}
