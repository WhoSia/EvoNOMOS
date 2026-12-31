package main

func (p *parser) parseCallArgs() {
	if p.isOp(")") {
		return
	}
	for {
		if p.acceptOp("**") {
			p.parseTest()
		} else if p.acceptOp("*") {
			p.parseTest()
		} else if p.isName() && p.at(1).Kind == tOp && p.at(1).Text == "=" {
			p.next()
			p.next()
			p.parseTest()
		} else {
			p.parseNamedExpr()
			if p.isCompStart() {
				p.parseComprehension()
				p.acceptOp(",")
				return
			}
		}
		if p.acceptOp(",") {
			if p.isOp(")") {
				return
			}
			continue
		}
		return
	}
}
