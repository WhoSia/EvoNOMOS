package main

// parseStatement parses a compound statement or one simple-statement line.
func (p *parser) parseStatement(top bool) []Stmt {
	t := p.peek()
	if t.Kind == tOp && t.Text == "@" {
		return []Stmt{p.parseDecorated(top)}
	}
	if t.Kind == tName {
		switch t.Text {
		case "async":
			p.next()
			if p.isKw("def") {
				return []Stmt{p.parseDef(true, top, nil)}
			}
			if p.isKw("for") {
				p.parseFor(true)
				return []Stmt{{Kind: 'o'}}
			}
			if p.isKw("with") {
				p.parseWith(true)
				return []Stmt{{Kind: 'o'}}
			}
			fail()
		case "def":
			return []Stmt{p.parseDef(false, top, nil)}
		case "class":
			return []Stmt{p.parseClass(top)}
		case "if":
			p.parseIf()
			return []Stmt{{Kind: 'o'}}
		case "while":
			p.parseWhile()
			return []Stmt{{Kind: 'o'}}
		case "for":
			p.parseFor(false)
			return []Stmt{{Kind: 'o'}}
		case "try":
			p.parseTry()
			return []Stmt{{Kind: 'o'}}
		case "with":
			p.parseWith(false)
			return []Stmt{{Kind: 'o'}}
		}
	}
	return p.parseSimpleLine()
}
