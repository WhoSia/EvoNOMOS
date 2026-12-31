package main

func (p *parser) parseLambda() *Expr {
	p.expectKw("lambda")
	p.parseParams(false, ":")
	p.expectOp(":")
	p.parseTest()
	return other()
}

func (p *parser) parseComprehension() {
	for {
		if p.isKw("async") && p.at(1).Kind == tName && p.at(1).Text == "for" {
			p.next()
		}
		p.expectKw("for")
		p.parseStarTargetsUntilIn()
		p.expectKw("in")
		p.parseOr()
		for p.isKw("if") {
			p.next()
			p.parseOr()
		}
		if p.isCompStart() {
			continue
		}
		return
	}
}
