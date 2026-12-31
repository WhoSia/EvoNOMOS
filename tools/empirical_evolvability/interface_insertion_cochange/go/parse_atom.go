package main

func (p *parser) parseStarNamed() *Expr {
	if p.acceptOp("*") {
		return &Expr{Kind: 'p', Val: p.parseNamedExpr()}
	}
	return p.parseNamedExpr()
}

// parseStarExprList parses star_expressions: comma-separated elements (a tuple node when commas occur).
func (p *parser) parseStarExprList() *Expr {
	first := p.parseStarNamed()
	if !p.isOp(",") {
		return first
	}
	elems := []*Expr{first}
	for p.acceptOp(",") {
		if !p.canStartExpr() {
			break
		}
		elems = append(elems, p.parseStarNamed())
	}
	return &Expr{Kind: 't', Elems: elems}
}

func (p *parser) parseAtom() *Expr {
	t := p.peek()
	switch t.Kind {
	case tName:
		switch {
		case t.Text == "True" || t.Text == "False" || t.Text == "None":
			p.next()
			return &Expr{Kind: 'x', KeywordConst: true}
		case keywords[t.Text]:
			fail()
		}
		p.next()
		return &Expr{Kind: 'n', Name: t.Text}
	case tNumber:
		p.next()
		return &Expr{Kind: 'x'}
	case tString:
		return p.parseStringAtom()
	case tOp:
		switch t.Text {
		case "...":
			p.next()
			return &Expr{Kind: 'x'}
		case "(":
			return p.parseParen()
		case "[":
			return p.parseList()
		case "{":
			return p.parseDictSet()
		}
	}
	fail()
	return nil
}

func (p *parser) parseStringAtom() *Expr {
	hasF, hasB, hasStr := false, false, false
	for p.peek().Kind == tString {
		t := p.next()
		hasF = hasF || t.HasF
		hasB = hasB || t.HasB
		hasStr = hasStr || t.StrStr
	}
	if hasB && (hasStr || hasF) {
		fail()
	}
	if hasF {
		return &Expr{Kind: 'x', FStr: true}
	}
	if hasB {
		return &Expr{Kind: 'x', BytesConst: true}
	}
	return &Expr{Kind: 'x', StrConst: true}
}
