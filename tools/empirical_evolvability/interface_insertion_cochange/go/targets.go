package main

// dotted mirrors K1.dotted for Name, Attribute and Subscript nodes.
func dotted(e *Expr) string {
	if e == nil {
		return ""
	}
	switch e.Kind {
	case 'n':
		return e.Name
	case 'a':
		d := dotted(e.Val)
		if d == "" {
			return ""
		}
		return d + "." + e.Attr
	case 's':
		return dotted(e.Val)
	}
	return ""
}

func lastPart(s string) string {
	for i := len(s) - 1; i >= 0; i-- {
		if s[i] == '.' {
			return s[i+1:]
		}
	}
	return s
}

// validTarget reports whether e can be an assignment target (starred only inside tuples/lists).
func validTarget(e *Expr) bool {
	if e == nil {
		return false
	}
	switch e.Kind {
	case 'n', 'a', 's':
		return true
	case 't', 'l':
		for _, el := range e.Elems {
			inner := el
			if el.Kind == 'p' {
				inner = el.Val
			}
			if inner.Kind == 'p' || !validTarget(inner) {
				return false
			}
		}
		return true
	}
	return false
}

func validTargetTop(e *Expr) bool {
	if e == nil || e.Kind == 'p' {
		return false
	}
	return validTarget(e)
}

func validSingleTarget(e *Expr) bool {
	if e == nil {
		return false
	}
	return e.Kind == 'n' || e.Kind == 'a' || e.Kind == 's'
}

func validateTarget(e *Expr) {
	if !validTargetTop(e) {
		fail()
	}
}

func validateSingleTarget(e *Expr) {
	if !validSingleTarget(e) {
		fail()
	}
}
