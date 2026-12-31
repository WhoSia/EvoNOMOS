package main

import (
	"bytes"
	"go/parser"
	"go/printer"
	"go/token"
)

type costKey struct {
	arm  string
	k, m int
	bits uint
	kind int
	prov int
}

type costCache map[costKey]cost

// costOf returns the measured edit cost of one event from signature state st. The cost is a pure
// function of (arm, k, m, state, event), so it is memoised over the small signature-state space.
func costOf(cache costCache, arm string, k, m int, st state, ev event) cost {
	key := costKey{arm: arm, k: k, m: m, bits: st.bits(m), kind: ev.kind, prov: ev.prov}
	if c, ok := cache[key]; ok {
		return c
	}
	next := st.clone()
	apply(&next, ev)
	c := measure(render(arm, k, m, st), render(arm, k, m, next))
	cache[key] = c
	return c
}

func measure(before, after map[string]string) cost {
	var c cost
	for path, b := range after {
		a, ok := before[path]
		if !ok || a == b {
			continue
		}
		c.Files++
		c.Decls += declDiff(a, b)
		c.Tokens += tokenDiff(a, b)
	}
	return c
}

func declDiff(a, b string) int {
	da, db := topDecls(a), topDecls(b)
	n := len(da)
	if len(db) < n {
		n = len(db)
	}
	d := len(da) - len(db)
	if d < 0 {
		d = -d
	}
	for i := 0; i < n; i++ {
		if da[i] != db[i] {
			d++
		}
	}
	return d
}

func topDecls(src string) []string {
	fset := token.NewFileSet()
	f, err := parser.ParseFile(fset, "x.go", src, 0)
	if err != nil {
		panic(err)
	}
	out := make([]string, 0, len(f.Decls))
	for _, decl := range f.Decls {
		var buf bytes.Buffer
		if err := printer.Fprint(&buf, fset, decl); err != nil {
			panic(err)
		}
		out = append(out, buf.String())
	}
	return out
}
