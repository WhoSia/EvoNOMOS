package main

func other() *Expr { return &Expr{Kind: 'x'} }

func (p *parser) parseNamedExpr() *Expr {
	e := p.parseTest()
	if p.isOp(":=") {
		if e.Kind != 'n' {
			fail()
		}
		p.next()
		p.parseTest()
		return &Expr{Kind: 'x', Val: e}
	}
	return e
}

func (p *parser) parseTest() *Expr {
	if p.isKw("lambda") {
		return p.parseLambda()
	}
	e := p.parseOr()
	if p.acceptKw("if") {
		p.parseOr()
		p.expectKw("else")
		p.parseTest()
		return other()
	}
	return e
}

func (p *parser) parseOr() *Expr {
	e := p.parseAnd()
	for p.acceptKw("or") {
		p.parseAnd()
		e = other()
	}
	return e
}

func (p *parser) parseAnd() *Expr {
	e := p.parseNot()
	for p.acceptKw("and") {
		p.parseNot()
		e = other()
	}
	return e
}

func (p *parser) parseNot() *Expr {
	if p.acceptKw("not") {
		p.parseNot()
		return other()
	}
	return p.parseComparison()
}

func (p *parser) parseComparison() *Expr {
	e := p.parseBitOr()
	for {
		switch {
		case p.isOp("<") || p.isOp(">") || p.isOp("==") || p.isOp(">=") || p.isOp("<=") || p.isOp("!="):
			p.next()
			p.parseBitOr()
		case p.isKw("in"):
			p.next()
			p.parseBitOr()
		case p.isKw("not") && p.at(1).Kind == tName && p.at(1).Text == "in":
			p.next()
			p.next()
			p.parseBitOr()
		case p.isKw("is"):
			p.next()
			if p.isKw("not") {
				p.next()
			}
			p.parseBitOr()
		default:
			return e
		}
		e = other()
	}
}
