package main

func (p *parser) parseSimpleLine() []Stmt {
	var out []Stmt
	for {
		out = append(out, p.parseSimpleStmt())
		if p.acceptOp(";") {
			if p.peek().Kind == tNewline || p.peek().Kind == tEOF {
				break
			}
			continue
		}
		break
	}
	if p.peek().Kind != tNewline {
		fail()
	}
	p.next()
	return out
}

func (p *parser) parseSimpleStmt() Stmt {
	t := p.peek()
	if t.Kind == tName {
		switch t.Text {
		case "import":
			p.parseImportName()
			return Stmt{Kind: 'o'}
		case "from":
			p.parseImportFrom()
			return Stmt{Kind: 'o'}
		case "raise":
			return p.parseRaise()
		case "pass", "break", "continue":
			p.next()
			return Stmt{Kind: 'o'}
		case "return":
			p.next()
			if !p.isEndOfSimple() {
				p.parseStarExprList()
			}
			return Stmt{Kind: 'o'}
		case "del":
			p.next()
			validateTarget(p.parseStarExprList())
			return Stmt{Kind: 'o'}
		case "assert":
			p.next()
			p.parseTest()
			if p.acceptOp(",") {
				p.parseTest()
			}
			return Stmt{Kind: 'o'}
		case "global", "nonlocal":
			p.next()
			p.expectName()
			for p.acceptOp(",") {
				p.expectName()
			}
			return Stmt{Kind: 'o'}
		case "yield":
			p.parseYield()
			return Stmt{Kind: 'o'}
		}
	}
	return p.parseExprStatement()
}
