package main

func (f *checkFlags) checkEvent(cs map[string]cost, k, m, kind int) {
	for _, a := range arms {
		if cs[a].Files != predFiles(a, k, m, kind) {
			f.EditCountMismatch++
		}
	}
	p, cc := cs[armPlacebo], cs[armConcrete]
	if p.Files != cc.Files || p.Decls < cc.Decls || p.Tokens < cc.Tokens {
		f.PlaceboViolations++
	}
	for _, a := range []string{armDip, armOver} {
		ca := cs[a]
		if ca.Decls-cc.Decls != ca.Files-cc.Files {
			f.DeclEqEditViolation++
		}
	}
}

func (f *checkFlags) binEvent(cs map[string]cost, armList []string, kind int, armSpec, armCon map[string]*classAcc) {
	for _, a := range armList {
		if kind == kindSpecific {
			armSpec[a].edit += float64(cs[a].Files)
			armSpec[a].tok += float64(cs[a].Tokens)
			armSpec[a].n++
		} else {
			armCon[a].edit += float64(cs[a].Files)
			armCon[a].tok += float64(cs[a].Tokens)
			armCon[a].n++
		}
	}
}

func binDiff(spec, con *classAcc, kind int, de, dt float64) {
	t := con
	if kind == kindSpecific {
		t = spec
	}
	t.edit += de
	t.tok += dt
	t.n++
}
