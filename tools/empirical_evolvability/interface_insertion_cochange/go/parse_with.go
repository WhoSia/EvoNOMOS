package main

func (p *parser) parseWith(async bool) {
	p.expectKw("with")
	p.parseWithItems()
	p.expectOp(":")
	p.parseSuite()
}

// parenHasWithItems tells whether a leading '(' starts a parenthesized with-item list.
func (p *parser) parenHasWithItems() bool {
	depth := 0
	for k := 0; ; k++ {
		t := p.at(k)
		if t.Kind == tEOF {
			return false
		}
		if t.Kind == tOp {
			switch t.Text {
			case "(", "[", "{":
				depth++
			case ")", "]", "}":
				depth--
				if depth == 0 {
					return false
				}
			case ",":
				if depth == 1 {
					return true
				}
			}
		}
		if depth == 1 && t.Kind == tName && t.Text == "as" {
			return true
		}
	}
}

func (p *parser) parseWithItems() {
	paren := false
	if p.isOp("(") && p.parenHasWithItems() {
		p.next()
		paren = true
	}
	for {
		if paren && p.isOp(")") {
			break
		}
		p.parseTest()
		if p.acceptKw("as") {
			if !validTargetTop(p.parseTargetEl()) {
				fail()
			}
		}
		if p.acceptOp(",") {
			if paren && p.isOp(")") {
				break
			}
			continue
		}
		break
	}
	if paren {
		p.expectOp(")")
	}
}
