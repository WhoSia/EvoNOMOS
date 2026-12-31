package main

func (p *parser) parseSubscript() {
	for {
		if p.acceptOp(":") {
			p.parseSliceRest()
		} else if p.isOp(",") || p.isOp("]") {
			fail()
		} else {
			if p.acceptOp("*") {
				p.parseTest()
			} else {
				p.parseNamedExpr()
			}
			if p.acceptOp(":") {
				p.parseSliceRest()
			}
		}
		if p.acceptOp(",") {
			if p.isOp("]") {
				return
			}
			continue
		}
		return
	}
}

func (p *parser) parseSliceRest() {
	if !p.isOp("]") && !p.isOp(",") && !p.isOp(":") {
		p.parseTest()
	}
	if p.acceptOp(":") {
		if !p.isOp("]") && !p.isOp(",") {
			p.parseTest()
		}
	}
}
