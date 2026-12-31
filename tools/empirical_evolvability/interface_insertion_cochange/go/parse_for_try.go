package main

func (p *parser) parseFor(async bool) {
	p.expectKw("for")
	p.parseStarTargetsUntilIn()
	p.expectKw("in")
	p.parseStarExprList()
	p.expectOp(":")
	p.parseSuite()
	if p.acceptKw("else") {
		p.expectOp(":")
		p.parseSuite()
	}
}

func (p *parser) parseTry() {
	p.expectKw("try")
	p.expectOp(":")
	p.parseSuite()
	handlers, hasFinally := 0, false
	for p.isKw("except") {
		p.next()
		p.acceptOp("*")
		if !p.isOp(":") {
			p.parseTest()
			if p.acceptKw("as") {
				p.expectName()
			}
		}
		p.expectOp(":")
		p.parseSuite()
		handlers++
	}
	if p.acceptKw("else") {
		if handlers == 0 {
			fail()
		}
		p.expectOp(":")
		p.parseSuite()
	}
	if p.acceptKw("finally") {
		p.expectOp(":")
		p.parseSuite()
		hasFinally = true
	}
	if handlers == 0 && !hasFinally {
		fail()
	}
}
