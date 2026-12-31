package main

import "strings"

var operators = []string{
	"**=", "//=", "<<=", ">>=", "...",
	"==", "!=", "<=", ">=", "<<", ">>", "**", "//", "+=", "-=", "*=", "/=",
	"%=", "&=", "|=", "^=", "@=", "->", ":=",
	"(", ")", "[", "]", "{", "}", ",", ":", ".", ";", "+", "-", "*", "/",
	"%", "&", "|", "^", "~", "<", ">", "=", "@",
}

func (l *lexer) scanOp() {
	rest := l.src[l.pos:]
	for _, op := range operators {
		if !strings.HasPrefix(rest, op) {
			continue
		}
		l.pos += len(op)
		switch op {
		case "(", "[", "{":
			want := byte(')')
			if op == "[" {
				want = ']'
			} else if op == "{" {
				want = '}'
			}
			l.closers = append(l.closers, want)
			l.depth++
		case ")", "]", "}":
			if l.depth == 0 || l.closers[l.depth-1] != op[0] {
				fail()
			}
			l.closers = l.closers[:l.depth-1]
			l.depth--
		}
		l.toks = append(l.toks, Token{Kind: tOp, Text: op})
		return
	}
	fail()
}
