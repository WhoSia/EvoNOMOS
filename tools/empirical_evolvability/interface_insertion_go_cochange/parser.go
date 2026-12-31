package main

import (
	"go/ast"
	"go/types"
	"strings"
)

// FileInfo is the declaration shape of one non-test Go source file.
type FileInfo struct {
	Imports []string
	Ifaces  map[string]map[string]string // interface name -> method name -> signature
	Types   map[string]bool              // declared non-interface type names
	Methods map[string]map[string]string // receiver type -> method name -> signature
	Exports []string                     // exported signature set (sorted)
}

// funcSig renders a parameter and result type list without parameter names.
func funcSig(ft *ast.FuncType) string {
	params := fieldTypes(ft.Params)
	res := fieldTypes(ft.Results)
	sig := "(" + strings.Join(params, ",") + ")"
	if len(res) == 1 {
		sig += "->" + res[0]
	} else if len(res) > 1 {
		sig += "->(" + strings.Join(res, ",") + ")"
	}
	if ft.TypeParams != nil {
		sig = "T" + sig
	}
	return sig
}

func fieldTypes(fl *ast.FieldList) []string {
	var out []string
	if fl == nil {
		return out
	}
	for _, field := range fl.List {
		t := types.ExprString(field.Type)
		n := len(field.Names)
		if n == 0 {
			n = 1
		}
		for i := 0; i < n; i++ {
			out = append(out, t)
		}
	}
	return out
}

// recvName is the base type name of a method receiver (pointer and type
// parameters stripped; the value/pointer distinction is ignored by design).
func recvName(expr ast.Expr) string {
	for {
		switch e := expr.(type) {
		case *ast.StarExpr:
			expr = e.X
		case *ast.ParenExpr:
			expr = e.X
		case *ast.IndexExpr:
			expr = e.X
		case *ast.IndexListExpr:
			expr = e.X
		case *ast.Ident:
			return e.Name
		default:
			return ""
		}
	}
}

// ifaceMethods returns an interface's method set; interfaces with embedded
// interfaces or type elements are unresolved and skipped.
func ifaceMethods(it *ast.InterfaceType) (map[string]string, bool) {
	methods := map[string]string{}
	for _, field := range it.Methods.List {
		if len(field.Names) == 0 {
			return nil, false
		}
		ft, ok := field.Type.(*ast.FuncType)
		if !ok {
			return nil, false
		}
		for _, name := range field.Names {
			methods[name.Name] = funcSig(ft)
		}
	}
	return methods, len(methods) > 0
}
