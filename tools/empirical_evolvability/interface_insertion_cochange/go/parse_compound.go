package main

func (p *parser) parseSuite() []Stmt {
	p.depth++
	defer func() { p.depth-- }()
	var out []Stmt
	if p.peek().Kind == tNewline {
		p.next()
		if p.peek().Kind != tIndent {
			fail()
		}
		p.next()
		for p.peek().Kind != tDedent {
			if p.peek().Kind == tEOF {
				fail()
			}
			if p.peek().Kind == tNewline {
				p.next()
				continue
			}
			out = append(out, p.parseStatement(false)...)
		}
		p.next()
		return out
	}
	return p.parseSimpleLine()
}

func (p *parser) parseIf() {
	p.expectKw("if")
	p.parseNamedExpr()
	p.expectOp(":")
	p.parseSuite()
	for p.isKw("elif") {
		p.next()
		p.parseNamedExpr()
		p.expectOp(":")
		p.parseSuite()
	}
	if p.acceptKw("else") {
		p.expectOp(":")
		p.parseSuite()
	}
}

func (p *parser) parseWhile() {
	p.expectKw("while")
	p.parseNamedExpr()
	p.expectOp(":")
	p.parseSuite()
	if p.acceptKw("else") {
		p.expectOp(":")
		p.parseSuite()
	}
}
