package main

import "unicode/utf8"

// scanFExpr scans one f-string replacement field after its opening brace.
func (l *lexer) scanFExpr() {
	depth := 0
	for {
		if l.pos >= len(l.src) {
			fail()
		}
		c := l.src[l.pos]
		switch {
		case c == '\'' || c == '"':
			l.scanString(l.pos, "", false)
		case c == '#':
			for l.pos < len(l.src) && l.src[l.pos] != '\n' && l.src[l.pos] != '\r' {
				l.pos++
			}
		case c == '{' || c == '[' || c == '(':
			depth++
			l.pos++
		case c == '}' || c == ']' || c == ')':
			if depth == 0 {
				if c != '}' {
					fail()
				}
				l.pos++
				return
			}
			depth--
			l.pos++
		case c == ':' && depth == 0:
			if l.pos+1 < len(l.src) && l.src[l.pos+1] == '=' {
				l.pos += 2
				continue
			}
			l.pos++
			l.scanFSpec()
			return
		case c == '\n' || c == '\r':
			l.consumeNewline()
		case c == '\\':
			l.pos++
			if l.pos < len(l.src) && (l.src[l.pos] == '\n' || l.src[l.pos] == '\r') {
				l.consumeNewline()
			}
		default:
			r, _ := utf8.DecodeRuneInString(l.src[l.pos:])
			if isIdentStart(r) {
				start := l.pos
				l.scanIdentNoEmit()
				word := l.src[start:l.pos]
				if l.pos < len(l.src) && (l.src[l.pos] == '\'' || l.src[l.pos] == '"') && validPrefix(word) {
					l.scanString(start, word, false)
				}
			} else {
				l.pos++
			}
		}
	}
}

func (l *lexer) scanIdentNoEmit() {
	for l.pos < len(l.src) {
		r, size := utf8.DecodeRuneInString(l.src[l.pos:])
		if !isIdentContinue(r) {
			return
		}
		l.pos += size
	}
}

// scanFSpec scans a format spec after its colon up to the closing brace.
func (l *lexer) scanFSpec() {
	for {
		if l.pos >= len(l.src) {
			fail()
		}
		switch c := l.src[l.pos]; c {
		case '}':
			l.pos++
			return
		case '{':
			l.pos++
			l.scanFExpr()
		case '\n', '\r':
			l.consumeNewline()
		default:
			l.pos++
		}
	}
}
