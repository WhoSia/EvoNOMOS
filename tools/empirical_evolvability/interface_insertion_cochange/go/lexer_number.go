package main

func isDigit(b byte) bool { return b >= '0' && b <= '9' }

func (l *lexer) scanDigits(ok func(byte) bool) int {
	n := 0
	for l.pos < len(l.src) && (ok(l.src[l.pos]) || l.src[l.pos] == '_') {
		if l.src[l.pos] != '_' {
			n++
		}
		l.pos++
	}
	return n
}

func (l *lexer) scanNumber() {
	start := l.pos
	if l.src[l.pos] == '0' && l.pos+1 < len(l.src) {
		switch l.src[l.pos+1] {
		case 'x', 'X':
			l.pos += 2
			if l.scanDigits(isHex) == 0 {
				fail()
			}
			l.emit(tNumber, l.src[start:l.pos])
			return
		case 'o', 'O':
			l.pos += 2
			if l.scanDigits(func(b byte) bool { return b >= '0' && b <= '7' }) == 0 {
				fail()
			}
			l.emit(tNumber, l.src[start:l.pos])
			return
		case 'b', 'B':
			l.pos += 2
			if l.scanDigits(func(b byte) bool { return b == '0' || b == '1' }) == 0 {
				fail()
			}
			l.emit(tNumber, l.src[start:l.pos])
			return
		}
	}
	intStart := l.pos
	l.scanDigits(isDigit)
	intDigits := l.src[intStart:l.pos]
	isFloat := false
	if l.pos < len(l.src) && l.src[l.pos] == '.' {
		isFloat = true
		l.pos++
		l.scanDigits(isDigit)
	}
	if l.pos < len(l.src) && (l.src[l.pos] == 'e' || l.src[l.pos] == 'E') {
		l.pos++
		if l.pos < len(l.src) && (l.src[l.pos] == '+' || l.src[l.pos] == '-') {
			l.pos++
		}
		if l.scanDigits(isDigit) == 0 {
			fail()
		}
		isFloat = true
	}
	if l.pos < len(l.src) && (l.src[l.pos] == 'j' || l.src[l.pos] == 'J') {
		l.pos++
	}
	if !isFloat && len(intDigits) > 1 && intDigits[0] == '0' {
		for i := 1; i < len(intDigits); i++ {
			if intDigits[i] >= '1' && intDigits[i] <= '9' {
				fail()
			}
		}
	}
	l.emit(tNumber, l.src[start:l.pos])
}
