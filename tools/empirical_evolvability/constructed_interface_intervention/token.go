package main

import (
	"go/scanner"
	"go/token"
)

// tokenDiff is the LCS token edit distance between two Go sources (go/scanner tokens, comments
// skipped by the default scanner mode).
func tokenDiff(a, b string) int {
	ta, tb := scanTokens(a), scanTokens(b)
	return len(ta) + len(tb) - 2*lcsLen(ta, tb)
}

func scanTokens(src string) []string {
	fset := token.NewFileSet()
	file := fset.AddFile("x.go", fset.Base(), len(src))
	var s scanner.Scanner
	s.Init(file, []byte(src), nil, 0)
	var out []string
	for {
		_, tok, lit := s.Scan()
		if tok == token.EOF {
			break
		}
		if lit == "" {
			lit = tok.String()
		}
		out = append(out, lit)
	}
	return out
}

func lcsLen(a, b []string) int {
	prev := make([]int, len(b)+1)
	cur := make([]int, len(b)+1)
	for i := 1; i <= len(a); i++ {
		for j := 1; j <= len(b); j++ {
			if a[i-1] == b[j-1] {
				cur[j] = prev[j-1] + 1
			} else if prev[j] >= cur[j-1] {
				cur[j] = prev[j]
			} else {
				cur[j] = cur[j-1]
			}
		}
		prev, cur = cur, prev
		for j := range cur {
			cur[j] = 0
		}
	}
	return prev[len(b)]
}
