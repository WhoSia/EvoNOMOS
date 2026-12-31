package main

func (p *parser) peek() Token { return p.toks[p.i] }

func (p *parser) at(k int) Token {
	if p.i+k >= len(p.toks) {
		return p.toks[len(p.toks)-1]
	}
	return p.toks[p.i+k]
}

func (p *parser) next() Token {
	t := p.toks[p.i]
	if t.Kind != tEOF {
		p.i++
	}
	return t
}

func (p *parser) isOp(s string) bool {
	t := p.peek()
	return t.Kind == tOp && t.Text == s
}

func (p *parser) isKw(s string) bool {
	t := p.peek()
	return t.Kind == tName && t.Text == s
}

func (p *parser) isName() bool {
	t := p.peek()
	return t.Kind == tName && !keywords[t.Text]
}

func (p *parser) acceptOp(s string) bool {
	if p.isOp(s) {
		p.i++
		return true
	}
	return false
}

func (p *parser) acceptKw(s string) bool {
	if p.isKw(s) {
		p.i++
		return true
	}
	return false
}

func (p *parser) expectOp(s string) {
	if !p.acceptOp(s) {
		fail()
	}
}

func (p *parser) expectKw(s string) {
	if !p.acceptKw(s) {
		fail()
	}
}

func (p *parser) expectName() string {
	if !p.isName() {
		fail()
	}
	return p.next().Text
}

func (p *parser) isEndOfSimple() bool {
	t := p.peek()
	return t.Kind == tNewline || t.Kind == tEOF || t.Kind == tOp && t.Text == ";"
}
