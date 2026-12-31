package main

import "testing"

func TestParseIfacesProtocolAndPrivateClass(t *testing.T) {
	src := "import typing\nclass P(typing.Protocol):\n    def m(self) -> None:\n        ...\nclass _Hidden:\n    pass\n"
	info := Parse([]byte(src))
	if info == nil {
		t.Fatal("parse returned nil")
	}
	if !info.Ifaces["P"] || info.Ifaces["_Hidden"] {
		t.Fatalf("ifaces = %v", info.Ifaces)
	}
	if len(info.Sigs) != 2 {
		t.Fatalf("sigs = %v", info.Sigs)
	}
	if !info.Sigs[classSigKey("P", []string{"typing.Protocol"})] {
		t.Fatalf("missing class sig in %v", info.Sigs)
	}
	if !info.Sigs[funcSigKey("P.m", paramInfo{Args: []string{"self"}})] {
		t.Fatalf("missing method sig in %v", info.Sigs)
	}
}

func TestParseModernExpressions(t *testing.T) {
	src := `xs = [k for k in d if k]
ys = {k: v for k, v in items}
setc = {x for x in xs}
gen = sum(x for x in xs)
py = f"{xs[0]!r:>{width}} and { {'a': 1}['a'] }"
if (n := len(xs)) > 0:
    ys = {**ys, "n": n}
with open("f") as fh:
    pass
try:
    raise ValueError("x") from None
except (ValueError, KeyError) as e:
    del xs[0]
`
	if Parse([]byte(src)) == nil {
		t.Fatal("modern syntax rejected")
	}
}
