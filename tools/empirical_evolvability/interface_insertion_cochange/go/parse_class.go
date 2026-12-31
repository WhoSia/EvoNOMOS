package main

import "strings"

func (p *parser) parseClass(top bool) Stmt {
	p.expectKw("class")
	name := p.expectName()
	if p.isOp("[") {
		p.skipBalanced()
	}
	var bases []string
	if p.acceptOp("(") {
		if !p.isOp(")") {
			bases = p.parseClassArgs()
		}
		p.expectOp(")")
	}
	p.expectOp(":")
	body := p.parseSuite()
	if !top {
		return Stmt{Kind: 'o'}
	}
	p.info.Classes = append(p.info.Classes, ClassDef{Name: name, Bases: bases})
	if isIface(bases, body) {
		p.info.Ifaces[name] = true
	}
	if !strings.HasPrefix(name, "_") {
		p.info.Sigs[classSigKey(name, bases)] = true
		for _, st := range body {
			if st.Kind == 'd' && (!strings.HasPrefix(st.Def.Name, "_") || st.Def.Name == "__init__") {
				p.info.Sigs[funcSigKey(name+"."+st.Def.Name, st.Def.Params)] = true
			}
		}
	}
	return Stmt{Kind: 'o'}
}

func (p *parser) parseClassArgs() []string {
	var bases []string
	for {
		if p.isOp("**") {
			p.next()
			p.parseTest()
		} else if p.acceptOp("*") {
			p.parseTest()
		} else if p.isName() && p.at(1).Kind == tOp && p.at(1).Text == "=" {
			p.next()
			p.next()
			p.parseTest()
		} else {
			e := p.parseNamedExpr()
			if d := dotted(e); d != "" {
				bases = append(bases, d)
			}
		}
		if p.acceptOp(",") {
			if p.isOp(")") {
				return bases
			}
			continue
		}
		return bases
	}
}
