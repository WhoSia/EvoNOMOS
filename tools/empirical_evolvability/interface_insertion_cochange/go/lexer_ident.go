package main

import (
	"strings"
	"unicode/utf8"
)

func (l *lexer) scanIdent() {
	start := l.pos
	for l.pos < len(l.src) {
		r, size := utf8.DecodeRuneInString(l.src[l.pos:])
		if !isIdentContinue(r) {
			break
		}
		l.pos += size
	}
	word := l.src[start:l.pos]
	if l.pos < len(l.src) && (l.src[l.pos] == '\'' || l.src[l.pos] == '"') && validPrefix(word) {
		l.scanString(start, word, true)
		return
	}
	l.emit(tName, word)
}

func validPrefix(p string) bool {
	switch strings.ToLower(p) {
	case "", "r", "u", "b", "f", "rb", "br", "fr", "rf":
		return true
	}
	return false
}
