package main

import (
	"strings"
	"unicode/utf8"
)

func isHex(b byte) bool {
	return isDigit(b) || b >= 'a' && b <= 'f' || b >= 'A' && b <= 'F'
}

func allHex(s string) bool {
	for i := 0; i < len(s); i++ {
		if !isHex(s[i]) {
			return false
		}
	}
	return true
}

func (l *lexer) scanEscape(raw, isB bool) {
	l.pos++
	if l.pos >= len(l.src) {
		fail()
	}
	c := l.src[l.pos]
	if c == '\n' || c == '\r' {
		l.consumeNewline()
		return
	}
	if raw {
		l.pos++
		return
	}
	switch c {
	case 'x':
		if l.pos+2 >= len(l.src) || !isHex(l.src[l.pos+1]) || !isHex(l.src[l.pos+2]) {
			fail()
		}
		l.pos += 3
	case 'u':
		if isB {
			l.pos++
			return
		}
		if l.pos+4 >= len(l.src) || !allHex(l.src[l.pos+1:l.pos+5]) {
			fail()
		}
		l.pos += 5
	case 'U':
		if isB {
			l.pos++
			return
		}
		if l.pos+8 >= len(l.src) || !allHex(l.src[l.pos+1:l.pos+9]) {
			fail()
		}
		l.pos += 9
	case 'N':
		if !isB && l.pos+1 < len(l.src) && l.src[l.pos+1] == '{' {
			j := strings.IndexByte(l.src[l.pos+2:], '}')
			if j < 0 {
				fail()
			}
			l.pos += 2 + j + 1
			return
		}
		l.pos++
	case '0', '1', '2', '3', '4', '5', '6', '7':
		n := 0
		for n < 3 && l.pos < len(l.src) && l.src[l.pos] >= '0' && l.src[l.pos] <= '7' {
			l.pos++
			n++
		}
	default:
		_, size := utf8.DecodeRuneInString(l.src[l.pos:])
		l.pos += size
	}
}
