package main

import (
	"fmt"
	"strings"
)

// placeboProvider is the concrete provider plus a forwarding Wrapper type inside the same package:
// a cosmetic wrapper with no new package, no interface and no dependency change.
func placeboProvider(i int, st state) string {
	var b strings.Builder
	b.WriteString(concreteProvider(i, st))
	b.WriteString("\n// Wrapper forwards to the package API without inverting any dependency.\ntype Wrapper struct{}\n\n")
	if st.prep2[i] {
		b.WriteString("func (Wrapper) Prep(x, lo int) int { return Prep(x, lo) }\n\n")
	} else {
		b.WriteString("func (Wrapper) Prep(x int) int { return Prep(x) }\n\n")
	}
	if st.contract2 {
		b.WriteString("func (Wrapper) Compute(x int, bias int) int { return Compute(x, bias) }\n")
	} else {
		b.WriteString("func (Wrapper) Compute(x int) int { return Compute(x) }\n")
	}
	return b.String()
}

func placeboClient(j, m int, st state) string {
	var b strings.Builder
	fmt.Fprintf(&b, "package client%d\n\nimport (\n", j)
	for i := 0; i < m; i++ {
		fmt.Fprintf(&b, "\t\"fixture/prov%d\"\n", i)
	}
	b.WriteString(")\n\nfunc Run(i, x int) int {\n\tswitch i {\n")
	for i := 0; i < m; i++ {
		prep := fmt.Sprintf("(prov%d.Wrapper{}).Prep(x)", i)
		if st.prep2[i] {
			prep = fmt.Sprintf("(prov%d.Wrapper{}).Prep(x, 0)", i)
		}
		call := fmt.Sprintf("(prov%d.Wrapper{}).Compute(%s)", i, prep)
		if st.contract2 {
			call = fmt.Sprintf("(prov%d.Wrapper{}).Compute(%s, 0)", i, prep)
		}
		fmt.Fprintf(&b, "\tcase %d:\n\t\treturn %s\n", i, call)
	}
	b.WriteString("\t}\n\treturn 0\n}\n")
	return b.String()
}
