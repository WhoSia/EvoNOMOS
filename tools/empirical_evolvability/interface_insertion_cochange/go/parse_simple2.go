package main

func (p *parser) parseRaise() Stmt {
	p.expectKw("raise")
	st := Stmt{Kind: 'r'}
	if p.isEndOfSimple() {
		return st
	}
	exc := p.parseTest()
	st.HasExc = true
	if exc.Kind == 'c' {
		exc = exc.Val
	}
	st.ExcDotted = dotted(exc)
	if p.acceptKw("from") {
		p.parseTest()
	}
	return st
}

func (p *parser) parseYield() {
	p.expectKw("yield")
	if p.isKw("from") {
		p.next()
		p.parseTest()
		return
	}
	if p.canStartExpr() {
		p.parseStarExprList()
	}
}

func (p *parser) canStartExpr() bool {
	t := p.peek()
	if t.Kind == tNumber || t.Kind == tString {
		return true
	}
	if t.Kind == tName {
		if !keywords[t.Text] {
			return true
		}
		switch t.Text {
		case "True", "False", "None", "not", "lambda", "await":
			return true
		}
		return false
	}
	if t.Kind == tOp {
		switch t.Text {
		case "(", "[", "{", "-", "+", "~", "...", "*":
			return true
		}
	}
	return false
}

func (p *parser) isAugAssign() bool {
	t := p.peek()
	if t.Kind != tOp {
		return false
	}
	switch t.Text {
	case "+=", "-=", "*=", "/=", "//=", "%=", "**=", ">>=", "<<=", "&=", "^=", "|=", "@=":
		return true
	}
	return false
}
