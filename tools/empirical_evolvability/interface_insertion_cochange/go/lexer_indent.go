package main

// handleIndent consumes blank and comment lines and compares the indentation
// of the next real line with the stack, as CPython's tokenizer does.
func (l *lexer) handleIndent() bool {
	for {
		col, alt := 0, 0
		for l.pos < len(l.src) {
			switch l.src[l.pos] {
			case ' ':
				col++
				alt++
				l.pos++
			case '\t':
				col = (col/8 + 1) * 8
				alt++
				l.pos++
			case '\f':
				col, alt = 0, 0
				l.pos++
			default:
				goto measured
			}
		}
	measured:
		if l.pos >= len(l.src) {
			l.finish()
			return false
		}
		c := l.src[l.pos]
		if c == '#' {
			for l.pos < len(l.src) && l.src[l.pos] != '\n' && l.src[l.pos] != '\r' {
				l.pos++
			}
			if l.pos < len(l.src) {
				l.consumeNewline()
			}
			continue
		}
		if c == '\n' || c == '\r' {
			l.consumeNewline()
			continue
		}
		top := l.indent[len(l.indent)-1]
		altTop := l.alt[len(l.alt)-1]
		switch {
		case col > top:
			l.indent = append(l.indent, col)
			l.alt = append(l.alt, alt)
			l.emit(tIndent, "")
		case col < top:
			for col < l.indent[len(l.indent)-1] {
				l.indent = l.indent[:len(l.indent)-1]
				l.alt = l.alt[:len(l.alt)-1]
				l.emit(tDedent, "")
			}
			if col != l.indent[len(l.indent)-1] {
				fail()
			}
			if alt != l.alt[len(l.alt)-1] {
				fail()
			}
		default:
			if alt != altTop {
				fail()
			}
		}
		l.lineStart = false
		return true
	}
}

// finish emits the implicit final newline, dedents and EOF.
func (l *lexer) finish() []Token {
	if !l.lineStart {
		l.emit(tNewline, "\n")
	}
	if l.depth > 0 {
		fail()
	}
	for len(l.indent) > 1 {
		l.indent = l.indent[:len(l.indent)-1]
		l.alt = l.alt[:len(l.alt)-1]
		l.emit(tDedent, "")
	}
	l.emit(tEOF, "")
	return l.toks
}
