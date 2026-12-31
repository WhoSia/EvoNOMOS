package main

import "strings"

func (l *lexer) scanString(start int, prefix string, emit bool) {
	low := strings.ToLower(prefix)
	raw := strings.ContainsRune(low, 'r')
	isB := strings.ContainsRune(low, 'b')
	isF := strings.ContainsRune(low, 'f')
	q := l.src[start+len(prefix)]
	qpos := start + len(prefix)
	triple := strings.HasPrefix(l.src[qpos:], string([]byte{q, q, q}))
	quoteLen := 1
	if triple {
		quoteLen = 3
	}
	l.pos = qpos + quoteLen
	for {
		if l.pos >= len(l.src) {
			fail()
		}
		c := l.src[l.pos]
		if c == '\\' {
			l.scanEscape(raw, isB)
			continue
		}
		if c == '\n' || c == '\r' {
			if !triple {
				fail()
			}
			l.consumeNewline()
			continue
		}
		if isF && c == '{' {
			if l.pos+1 < len(l.src) && l.src[l.pos+1] == '{' {
				l.pos += 2
				continue
			}
			l.pos++
			l.scanFExpr()
			continue
		}
		if isF && c == '}' && l.pos+1 < len(l.src) && l.src[l.pos+1] == '}' {
			l.pos += 2
			continue
		}
		if c == q {
			if triple {
				if strings.HasPrefix(l.src[l.pos:], string([]byte{q, q, q})) {
					l.pos += 3
					break
				}
				l.pos++
				continue
			}
			l.pos++
			break
		}
		l.pos++
	}
	if emit {
		l.toks = append(l.toks, Token{Kind: tString, Text: l.src[start:l.pos],
			HasF: isF, HasB: isB, StrStr: !isF && !isB})
	}
}
