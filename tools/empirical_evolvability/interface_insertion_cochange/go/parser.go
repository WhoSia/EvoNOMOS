package main

import "sort"

type parser struct {
	toks  []Token
	i     int
	info  *FileInfo
	depth int
}

// Parse returns the FileInfo of a Python source blob, or nil when ast.parse fails.
func Parse(data []byte) (info *FileInfo) {
	defer func() {
		if r := recover(); r != nil {
			if _, ok := r.(parseFail); ok {
				info = nil
				return
			}
			panic(r)
		}
	}()
	src, ok := decodeSource(data)
	if !ok {
		return nil
	}
	lx := newLexer(src)
	toks := lx.run()
	p := &parser{toks: toks, info: &FileInfo{Ifaces: map[string]bool{}, Sigs: map[string]bool{}}}
	p.parseModule()
	sort.SliceStable(p.info.Imports, func(i, j int) bool {
		return p.info.Imports[i].Depth < p.info.Imports[j].Depth
	})
	return p.info
}

func (p *parser) parseModule() {
	for {
		t := p.peek()
		if t.Kind == tEOF {
			return
		}
		if t.Kind == tNewline {
			p.i++
			continue
		}
		if t.Kind == tIndent || t.Kind == tDedent {
			fail()
		}
		p.parseStatement(true)
	}
}
