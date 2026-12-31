package main

import "unicode/utf8"

type lexer struct {
	src       string
	pos       int
	line      int
	toks      []Token
	indent    []int
	alt       []int
	depth     int
	closers   []byte
	lineStart bool
}

func newLexer(src string) *lexer {
	return &lexer{src: src, line: 1, lineStart: true, indent: []int{0}, alt: []int{0}}
}

func (l *lexer) emit(k TokKind, text string) {
	l.toks = append(l.toks, Token{Kind: k, Text: text})
}

func (l *lexer) consumeNewline() {
	if l.src[l.pos] == '\r' && l.pos+1 < len(l.src) && l.src[l.pos+1] == '\n' {
		l.pos++
	}
	l.pos++
	l.line++
}

func (l *lexer) skipInlineSpace() {
	for l.pos < len(l.src) {
		c := l.src[l.pos]
		if c == ' ' || c == '\t' || c == '\f' {
			l.pos++
		} else {
			return
		}
	}
}

func (l *lexer) run() []Token {
	for {
		if l.lineStart && l.depth == 0 {
			if !l.handleIndent() {
				return l.toks
			}
		}
		l.skipInlineSpace()
		if l.pos >= len(l.src) {
			return l.finish()
		}
		c := l.src[l.pos]
		switch {
		case c == '#':
			for l.pos < len(l.src) && l.src[l.pos] != '\n' && l.src[l.pos] != '\r' {
				l.pos++
			}
		case c == '\n' || c == '\r':
			l.consumeNewline()
			if l.depth == 0 {
				l.emit(tNewline, "\n")
				l.lineStart = true
			}
		case c == '\\':
			l.pos++
			if l.pos >= len(l.src) || (l.src[l.pos] != '\n' && l.src[l.pos] != '\r') {
				fail()
			}
			l.consumeNewline()
		case c == '\'' || c == '"':
			l.scanString(l.pos, "", true)
		case c >= '0' && c <= '9' || c == '.' && l.pos+1 < len(l.src) && isDigit(l.src[l.pos+1]):
			l.scanNumber()
		default:
			r, _ := utf8.DecodeRuneInString(l.src[l.pos:])
			if isIdentStart(r) {
				l.scanIdent()
			} else {
				l.scanOp()
			}
		}
	}
}
