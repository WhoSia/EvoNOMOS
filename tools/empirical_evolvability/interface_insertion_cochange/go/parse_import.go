package main

func (p *parser) expectDottedName() string {
	name := p.expectName()
	for p.acceptOp(".") {
		name += "." + p.expectName()
	}
	return name
}

func (p *parser) recordImport(imp Import) {
	imp.Depth = p.depth + 1
	p.info.Imports = append(p.info.Imports, imp)
}

func (p *parser) parseImportName() {
	p.expectKw("import")
	for {
		name := p.expectDottedName()
		asname := ""
		if p.acceptKw("as") {
			asname = p.expectName()
		}
		p.recordImport(Import{Kind: "import", Name: name, Asname: asname})
		if !p.acceptOp(",") {
			return
		}
	}
}

func (p *parser) parseImportFrom() {
	p.expectKw("from")
	level := 0
	for p.isOp(".") || p.isOp("...") {
		if p.isOp("...") {
			level += 3
		} else {
			level++
		}
		p.next()
	}
	module := ""
	if !p.isKw("import") {
		module = p.expectDottedName()
	}
	p.expectKw("import")
	if p.acceptOp("*") {
		p.recordImport(Import{Kind: "from", Module: module, Name: "*", Level: level})
		return
	}
	paren := p.acceptOp("(")
	count := 0
	for {
		if paren && p.isOp(")") {
			break
		}
		name := p.expectName()
		asname := ""
		if p.acceptKw("as") {
			asname = p.expectName()
		}
		p.recordImport(Import{Kind: "from", Module: module, Name: name, Asname: asname, Level: level})
		count++
		if p.acceptOp(",") {
			if paren && p.isOp(")") {
				break
			}
			continue
		}
		break
	}
	if paren {
		if count == 0 {
			fail()
		}
		p.expectOp(")")
	}
}
