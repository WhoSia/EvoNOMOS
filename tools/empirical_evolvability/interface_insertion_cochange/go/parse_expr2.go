package main

func (p *parser) parseBitOr() *Expr {
	e := p.parseBitXor()
	for p.acceptOp("|") {
		p.parseBitXor()
		e = other()
	}
	return e
}

func (p *parser) parseBitXor() *Expr {
	e := p.parseBitAnd()
	for p.acceptOp("^") {
		p.parseBitAnd()
		e = other()
	}
	return e
}

func (p *parser) parseBitAnd() *Expr {
	e := p.parseShift()
	for p.acceptOp("&") {
		p.parseShift()
		e = other()
	}
	return e
}

func (p *parser) parseShift() *Expr {
	e := p.parseSum()
	for p.isOp("<<") || p.isOp(">>") {
		p.next()
		p.parseSum()
		e = other()
	}
	return e
}

func (p *parser) parseSum() *Expr {
	e := p.parseTerm()
	for p.isOp("+") || p.isOp("-") {
		p.next()
		p.parseTerm()
		e = other()
	}
	return e
}

func (p *parser) parseTerm() *Expr {
	e := p.parseFactor()
	for p.isOp("*") || p.isOp("@") || p.isOp("/") || p.isOp("//") || p.isOp("%") {
		p.next()
		p.parseFactor()
		e = other()
	}
	return e
}

func (p *parser) parseFactor() *Expr {
	if p.isOp("+") || p.isOp("-") || p.isOp("~") {
		p.next()
		p.parseFactor()
		return other()
	}
	return p.parsePower()
}

func (p *parser) parsePower() *Expr {
	e := p.parseAwaitPrimary()
	if p.acceptOp("**") {
		p.parseFactor()
		return other()
	}
	return e
}

func (p *parser) parseAwaitPrimary() *Expr {
	if p.acceptKw("await") {
		p.parsePrimary()
		return other()
	}
	return p.parsePrimary()
}
