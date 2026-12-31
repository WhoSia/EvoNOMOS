package main

import "strings"

func (p *parser) parseDecorated(top bool) Stmt {
	var decs []*Expr
	for p.isOp("@") {
		p.next()
		decs = append(decs, p.parseNamedExpr())
		if p.peek().Kind != tNewline {
			fail()
		}
		p.next()
	}
	if p.isKw("class") {
		return p.parseClass(top)
	}
	if p.isKw("async") {
		p.next()
		if !p.isKw("def") {
			fail()
		}
		return p.parseDef(true, top, decs)
	}
	if p.isKw("def") {
		return p.parseDef(false, top, decs)
	}
	fail()
	return Stmt{}
}

// skipBalanced skips a bracketed type parameter list.
func (p *parser) skipBalanced() {
	open := p.peek().Text
	close := map[string]string{"(": ")", "[": "]", "{": "}"}[open]
	depth := 0
	for {
		t := p.next()
		if t.Kind == tEOF {
			fail()
		}
		if t.Kind != tOp {
			continue
		}
		if t.Text == open {
			depth++
		} else if t.Text == close {
			depth--
			if depth == 0 {
				return
			}
		}
	}
}

func (p *parser) parseDef(async bool, top bool, decs []*Expr) Stmt {
	p.expectKw("def")
	name := p.expectName()
	if p.isOp("[") {
		p.skipBalanced()
	}
	p.expectOp("(")
	pi := p.parseParams(true, ")")
	p.expectOp(")")
	if p.acceptOp("->") {
		p.parseTest()
	}
	p.expectOp(":")
	body := p.parseSuite()
	def := &DefInfo{Name: name, Params: pi, Decorators: decs, Body: body}
	if top && !strings.HasPrefix(name, "_") {
		p.info.Sigs[funcSigKey(name, pi)] = true
	}
	return Stmt{Kind: 'd', Def: def}
}
