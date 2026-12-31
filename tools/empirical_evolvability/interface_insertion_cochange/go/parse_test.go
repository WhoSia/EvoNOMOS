package main

import "testing"

func TestParseImportsAndSignatures(t *testing.T) {
	src := `from pkg.iface import Runner
import os.path as p

class Prov(Runner):
    """doc"""

    def __init__(self, x, /, y=1, *args, z, w=2, **kw):
        ...

    def _hidden(self):
        pass

    @abc.abstractmethod
    def run(self, x):
        raise NotImplementedError('x')

def top(a, b=3, *, c):
    pass

def _private():
    pass
`
	info := Parse([]byte(src))
	if info == nil {
		t.Fatal("parse returned nil")
	}
	if len(info.Imports) != 2 {
		t.Fatalf("imports = %v", info.Imports)
	}
	if imp := info.Imports[0]; imp.Kind != "from" || imp.Module != "pkg.iface" || imp.Name != "Runner" {
		t.Fatalf("import 0 = %+v", imp)
	}
	if imp := info.Imports[1]; imp.Kind != "import" || imp.Name != "os.path" || imp.Asname != "p" {
		t.Fatalf("import 1 = %+v", imp)
	}
	if len(info.Classes) != 1 || info.Classes[0].Name != "Prov" || len(info.Classes[0].Bases) != 1 ||
		info.Classes[0].Bases[0] != "Runner" {
		t.Fatalf("classes = %+v", info.Classes)
	}
	if !info.Ifaces["Prov"] {
		t.Fatalf("ifaces = %v", info.Ifaces)
	}
	initParams := paramInfo{PosOnly: []string{"self", "x"}, Args: []string{"y"}, KwOnly: []string{"z", "w"},
		Vararg: "args", HasVararg: true, Kwarg: "kw", HasKwarg: true, NDefaults: 1, NKwDefaults: 1}
	want := []string{
		classSigKey("Prov", []string{"Runner"}),
		funcSigKey("Prov.__init__", initParams),
		funcSigKey("Prov.run", paramInfo{Args: []string{"self", "x"}}),
		funcSigKey("top", paramInfo{Args: []string{"a", "b"}, KwOnly: []string{"c"}, NDefaults: 1}),
	}
	if len(info.Sigs) != len(want) {
		t.Fatalf("sigs count = %d, want %d", len(info.Sigs), len(want))
	}
	for _, k := range want {
		if !info.Sigs[k] {
			t.Fatalf("missing sig %q in %v", k, info.Sigs)
		}
	}
}

func TestParseRelativeImportsAndDepth(t *testing.T) {
	src := "def f():\n    import inner\nfrom . import x\nfrom ..a import (b as c, d,)\nimport outer\n"
	info := Parse([]byte(src))
	if info == nil {
		t.Fatal("parse returned nil")
	}
	if len(info.Imports) != 5 {
		t.Fatalf("imports = %+v", info.Imports)
	}
	// top-level imports (depth 1) come before the nested one, in source order.
	if imp := info.Imports[0]; imp.Name != "x" || imp.Module != "" || imp.Level != 1 {
		t.Fatalf("rel import = %+v", imp)
	}
	if imp := info.Imports[1]; imp.Module != "a" || imp.Level != 2 || imp.Name != "b" || imp.Asname != "c" {
		t.Fatalf("parent import = %+v", imp)
	}
	if imp := info.Imports[2]; imp.Name != "d" || imp.Level != 2 {
		t.Fatalf("paren import = %+v", imp)
	}
	if imp := info.Imports[3]; imp.Name != "outer" || imp.Depth != 1 {
		t.Fatalf("outer import = %+v", imp)
	}
	if imp := info.Imports[4]; imp.Name != "inner" || imp.Depth != 2 {
		t.Fatalf("inner import = %+v", imp)
	}
}
