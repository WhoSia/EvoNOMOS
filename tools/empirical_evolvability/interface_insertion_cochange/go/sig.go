package main

import (
	"strconv"
	"strings"
)

const sep = "\x1f"
const listSep = "\x1e"

// classSigKey encodes ("class", name, bases).
func classSigKey(name string, bases []string) string {
	return "c" + sep + name + sep + strings.Join(bases, listSep)
}

// funcSigKey encodes the K1 sig tuple without the ast node objects.
func funcSigKey(qual string, pi paramInfo) string {
	flags := ""
	if pi.HasVararg {
		flags += "v"
	}
	if pi.HasKwarg {
		flags += "k"
	}
	parts := []string{
		"f", qual,
		strings.Join(pi.PosOnly, listSep),
		strings.Join(pi.Args, listSep),
		strings.Join(pi.KwOnly, listSep),
		pi.Vararg, pi.Kwarg, flags,
		strconv.Itoa(pi.NDefaults), strconv.Itoa(pi.NKwDefaults),
	}
	return strings.Join(parts, sep)
}

func isAbstract(def *DefInfo) bool {
	for _, d := range def.Decorators {
		e := d
		if e.Kind == 'c' {
			e = e.Val
		}
		if lastPart(dotted(e)) == "abstractmethod" {
			return true
		}
	}
	body := def.Body
	if len(body) > 0 && body[0].Kind == 'e' && body[0].StrConst {
		body = body[1:]
	}
	if len(body) == 1 && body[0].Kind == 'r' && body[0].HasExc {
		return lastPart(body[0].ExcDotted) == "NotImplementedError"
	}
	return false
}

func isIface(bases []string, body []Stmt) bool {
	for _, b := range bases {
		last := lastPart(b)
		if last == "Protocol" || last == "ABC" {
			return true
		}
	}
	for _, st := range body {
		if st.Kind == 'd' && isAbstract(st.Def) {
			return true
		}
	}
	return false
}
