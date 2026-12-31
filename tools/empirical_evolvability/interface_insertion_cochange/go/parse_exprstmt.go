package main

func (p *parser) parseExprStatement() Stmt {
	first := p.parseStarExprList()
	if p.isOp(":") {
		validateSingleTarget(first)
		p.next()
		p.parseTest()
		if p.acceptOp("=") {
			p.parseRHS()
		}
		return Stmt{Kind: 'o'}
	}
	if p.isAugAssign() {
		validateSingleTarget(first)
		p.next()
		p.parseRHS()
		return Stmt{Kind: 'o'}
	}
	target := first
	for p.isOp("=") {
		validateTarget(target)
		p.next()
		if p.isKw("yield") {
			p.parseYield()
			return Stmt{Kind: 'o'}
		}
		target = p.parseStarExprList()
	}
	if target == first {
		return Stmt{Kind: 'e', StrConst: first.StrConst}
	}
	return Stmt{Kind: 'o'}
}

func (p *parser) parseRHS() {
	if p.isKw("yield") {
		p.parseYield()
		return
	}
	p.parseStarExprList()
}
