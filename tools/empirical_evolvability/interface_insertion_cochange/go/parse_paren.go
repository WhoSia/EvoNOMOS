package main

func (p *parser) isCompStart() bool {
	if p.isKw("for") {
		return true
	}
	return p.isKw("async") && p.at(1).Kind == tName && p.at(1).Text == "for"
}

func (p *parser) parseParen() *Expr {
	p.expectOp("(")
	if p.acceptOp(")") {
		return &Expr{Kind: 't'}
	}
	if p.isKw("yield") {
		p.parseYield()
		p.expectOp(")")
		return other()
	}
	first := p.parseStarNamed()
	if p.isCompStart() {
		p.parseComprehension()
		p.expectOp(")")
		return other()
	}
	if p.acceptOp(",") {
		elems := []*Expr{first}
		for !p.isOp(")") {
			elems = append(elems, p.parseStarNamed())
			if !p.acceptOp(",") {
				break
			}
		}
		p.expectOp(")")
		return &Expr{Kind: 't', Elems: elems}
	}
	p.expectOp(")")
	return first
}

func (p *parser) parseList() *Expr {
	p.expectOp("[")
	if p.acceptOp("]") {
		return &Expr{Kind: 'l'}
	}
	first := p.parseStarNamed()
	if p.isCompStart() {
		p.parseComprehension()
		p.expectOp("]")
		return other()
	}
	elems := []*Expr{first}
	for p.acceptOp(",") {
		if p.isOp("]") {
			break
		}
		elems = append(elems, p.parseStarNamed())
	}
	p.expectOp("]")
	return &Expr{Kind: 'l', Elems: elems}
}
