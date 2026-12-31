package main

type paramInfo struct {
	PosOnly     []string
	Args        []string
	KwOnly      []string
	Vararg      string
	HasVararg   bool
	Kwarg       string
	HasKwarg    bool
	NDefaults   int
	NKwDefaults int
}

type paramState struct {
	pi             paramInfo
	pos            []string
	slashAt        int
	seenSlash      bool
	kwMode         bool
	bareStar       bool
	seenDefaultPos bool
	names          map[string]bool
}

// parseParams parses a parameter list up to closer (')' for def, ':' for lambda).
func (p *parser) parseParams(allowAnn bool, closer string) paramInfo {
	st := &paramState{slashAt: -1, names: map[string]bool{}}
	for {
		if p.isOp(closer) {
			break
		}
		p.parseParamItem(st, allowAnn)
		if !p.acceptOp(",") {
			break
		}
	}
	if !p.isOp(closer) {
		fail()
	}
	return st.finish()
}

func (st *paramState) finish() paramInfo {
	pi := st.pi
	if st.bareStar && len(pi.KwOnly) == 0 {
		fail()
	}
	if st.slashAt >= 0 {
		pi.PosOnly = append(pi.PosOnly, st.pos[:st.slashAt]...)
		pi.Args = append(pi.Args, st.pos[st.slashAt:]...)
	} else {
		pi.Args = append(pi.Args, st.pos...)
	}
	return pi
}
