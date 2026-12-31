package main

func (p *parser) parseTargetEl() *Expr {
	if p.acceptOp("*") {
		return &Expr{Kind: 'p', Val: p.parseTargetEl()}
	}
	e := p.parseAtom()
	for {
		if p.acceptOp(".") {
			e = &Expr{Kind: 'a', Val: e, Attr: p.expectName()}
		} else if p.acceptOp("[") {
			p.parseSubscript()
			p.expectOp("]")
			e = &Expr{Kind: 's', Val: e}
		} else {
			return e
		}
	}
}

// parseStarTargetsUntilIn parses a for-loop or comprehension target list.
func (p *parser) parseStarTargetsUntilIn() {
	elems := []*Expr{p.parseTargetEl()}
	comma := false
	for p.acceptOp(",") {
		comma = true
		if p.isKw("in") {
			break
		}
		elems = append(elems, p.parseTargetEl())
	}
	if !comma {
		if !validTargetTop(elems[0]) {
			fail()
		}
		return
	}
	for _, el := range elems {
		inner := el
		if el.Kind == 'p' {
			inner = el.Val
		}
		if inner.Kind == 'p' || !validTarget(inner) {
			fail()
		}
	}
}
