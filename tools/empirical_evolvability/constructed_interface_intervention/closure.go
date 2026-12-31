package main

import (
	"go/parser"
	"go/token"
	"strings"
)

type closureResult struct {
	Local   float64 `json:"local"`
	Global  int     `json:"global"`
	Edges   int     `json:"edges"`
	Modules int     `json:"modules"`
}

func moduleOf(path string) string {
	if path == "main.go" {
		return "main"
	}
	return strings.Split(path, "/")[0]
}

// fixtureImports builds the package import graph from go/parser imports of a rendered fixture.
func fixtureImports(files map[string]string) map[string][]string {
	g := map[string][]string{}
	for path, src := range files {
		mod := moduleOf(path)
		if _, ok := g[mod]; !ok {
			g[mod] = nil
		}
		fset := token.NewFileSet()
		f, err := parser.ParseFile(fset, path, src, parser.ImportsOnly)
		if err != nil {
			panic(err)
		}
		seen := map[string]bool{}
		for _, imp := range f.Imports {
			p := strings.Trim(imp.Path.Value, "\"")
			if !strings.HasPrefix(p, "fixture/") {
				continue
			}
			t := strings.TrimPrefix(p, "fixture/")
			if !seen[t] {
				seen[t] = true
				g[mod] = append(g[mod], t)
			}
		}
	}
	return g
}

func closureSize(g map[string][]string, seeds []string) int {
	rev := map[string][]string{}
	for mod, imps := range g {
		for _, t := range imps {
			rev[t] = append(rev[t], mod)
		}
	}
	seen := map[string]bool{}
	stack := append([]string(nil), seeds...)
	for _, s := range seeds {
		seen[s] = true
	}
	for len(stack) > 0 {
		x := stack[len(stack)-1]
		stack = stack[:len(stack)-1]
		for _, y := range rev[x] {
			if !seen[y] {
				seen[y] = true
				stack = append(stack, y)
			}
		}
	}
	return len(seen)
}
