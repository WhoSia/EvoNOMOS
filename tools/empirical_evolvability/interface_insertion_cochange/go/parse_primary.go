package main

func (p *parser) parseDictSet() *Expr {
	p.expectOp("{")
	if p.acceptOp("}") {
		return other()
	}
	if p.isOp("**") {
		p.next()
		p.parseOr()
		p.parseDictRest()
		return other()
	}
	first := p.parseStarNamed()
	if p.acceptOp(":") {
		if first.Kind == 'p' {
			fail()
		}
		p.parseTest()
		if p.isCompStart() {
			p.parseComprehension()
			p.expectOp("}")
			return other()
		}
		p.parseDictRest()
		return other()
	}
	if p.isCompStart() {
		p.parseComprehension()
		p.expectOp("}")
		return other()
	}
	for p.acceptOp(",") {
		if p.isOp("}") {
			break
		}
		p.parseStarNamed()
	}
	p.expectOp("}")
	return other()
}

func (p *parser) parseDictRest() {
	for p.acceptOp(",") {
		if p.isOp("}") {
			break
		}
		if p.acceptOp("**") {
			p.parseOr()
			continue
		}
		p.parseNamedExpr()
		p.expectOp(":")
		p.parseTest()
	}
	p.expectOp("}")
}

func (p *parser) parsePrimary() *Expr {
	e := p.parseAtom()
	for {
		switch {
		case p.acceptOp("."):
			e = &Expr{Kind: 'a', Val: e, Attr: p.expectName()}
		case p.acceptOp("("):
			p.parseCallArgs()
			p.expectOp(")")
			e = &Expr{Kind: 'c', Val: e}
		case p.acceptOp("["):
			p.parseSubscript()
			p.expectOp("]")
			e = &Expr{Kind: 's', Val: e}
		default:
			return e
		}
	}
}
