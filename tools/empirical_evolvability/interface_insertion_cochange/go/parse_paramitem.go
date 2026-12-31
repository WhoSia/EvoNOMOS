package main

func (p *parser) skipAnnotation(allow bool) {
	if allow && p.acceptOp(":") {
		p.parseTest()
	}
}

func (st *paramState) addName(name string) {
	if st.names[name] {
		fail()
	}
	st.names[name] = true
}

func (p *parser) parseParamItem(st *paramState, allowAnn bool) {
	pi := &st.pi
	switch {
	case p.isOp("/"):
		if st.seenSlash || st.kwMode || len(st.pos) == 0 {
			fail()
		}
		st.seenSlash = true
		st.slashAt = len(st.pos)
		p.next()
	case p.isOp("*"):
		if st.kwMode || pi.HasKwarg {
			fail()
		}
		p.next()
		st.kwMode = true
		if p.isName() {
			name := p.next().Text
			st.addName(name)
			pi.Vararg, pi.HasVararg = name, true
			p.skipAnnotation(allowAnn)
		} else {
			st.bareStar = true
		}
	case p.isOp("**"):
		if pi.HasKwarg {
			fail()
		}
		p.next()
		name := p.expectName()
		st.addName(name)
		pi.Kwarg, pi.HasKwarg = name, true
		p.skipAnnotation(allowAnn)
	default:
		if pi.HasKwarg || !p.isName() {
			fail()
		}
		name := p.next().Text
		st.addName(name)
		p.skipAnnotation(allowAnn)
		if st.kwMode {
			if p.acceptOp("=") {
				p.parseTest()
				pi.NKwDefaults++
			}
			pi.KwOnly = append(pi.KwOnly, name)
			return
		}
		if p.acceptOp("=") {
			p.parseTest()
			pi.NDefaults++
			st.seenDefaultPos = true
		} else if st.seenDefaultPos {
			fail()
		}
		st.pos = append(st.pos, name)
	}
}
