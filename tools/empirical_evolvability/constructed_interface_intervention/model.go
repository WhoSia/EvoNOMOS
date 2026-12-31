package main

import "fmt"

const (
	armConcrete = "concrete"
	armDip      = "dip"
	armOver     = "over"
	armPlacebo  = "placebo"
)

const (
	kindSpecific = 0
	kindContract = 1
)

type state struct {
	prep2     []bool
	contract2 bool
}

func initialState(m int) state { return state{prep2: make([]bool, m)} }

func (st state) clone() state {
	return state{prep2: append([]bool(nil), st.prep2...), contract2: st.contract2}
}

type event struct {
	kind int
	prov int
}

func apply(st *state, ev event) {
	if ev.kind == kindContract {
		st.contract2 = !st.contract2
		return
	}
	st.prep2[ev.prov] = !st.prep2[ev.prov]
}

// bits encodes the signature state: bit 0 contract arity, bit i+1 provider i prep arity.
func (st state) bits(m int) uint {
	b := uint(0)
	if st.contract2 {
		b |= 1
	}
	for i := 0; i < m; i++ {
		if st.prep2[i] {
			b |= 1 << uint(i+1)
		}
	}
	return b
}

type cost struct {
	Files  int
	Decls  int
	Tokens int
}

var arms = []string{armConcrete, armDip, armOver, armPlacebo}

func provPkg(i int) string { return fmt.Sprintf("prov%d", i) }
