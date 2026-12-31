package main

import (
	"fmt"
	"strings"
)

func concreteProvider(i int, st state) string {
	var b strings.Builder
	mult := i + 1
	fmt.Fprintf(&b, "package prov%d\n\n", i)
	if st.prep2[i] {
		b.WriteString("func Prep(x, lo int) int {\n\tif x < lo {\n\t\treturn lo\n\t}\n\treturn x\n}\n\n")
	} else {
		b.WriteString("func Prep(x int) int {\n\tif x < 0 {\n\t\treturn 0\n\t}\n\treturn x\n}\n\n")
	}
	args := "x"
	if st.prep2[i] {
		args = "x, 0"
	}
	if st.contract2 {
		fmt.Fprintf(&b, "func Compute(x int, bias int) int {\n\treturn (Prep(%s) * %d + bias) %% 97\n}\n", args, mult)
	} else {
		fmt.Fprintf(&b, "func Compute(x int) int {\n\treturn (Prep(%s) * %d) %% 97\n}\n", args, mult)
	}
	return b.String()
}

func concreteClient(j, m int, st state) string {
	var b strings.Builder
	fmt.Fprintf(&b, "package client%d\n\nimport (\n", j)
	for i := 0; i < m; i++ {
		fmt.Fprintf(&b, "\t\"fixture/prov%d\"\n", i)
	}
	b.WriteString(")\n\nfunc Run(i, x int) int {\n\tswitch i {\n")
	for i := 0; i < m; i++ {
		prep := fmt.Sprintf("prov%d.Prep(x)", i)
		if st.prep2[i] {
			prep = fmt.Sprintf("prov%d.Prep(x, 0)", i)
		}
		call := fmt.Sprintf("prov%d.Compute(%s)", i, prep)
		if st.contract2 {
			call = fmt.Sprintf("prov%d.Compute(%s, 0)", i, prep)
		}
		fmt.Fprintf(&b, "\tcase %d:\n\t\treturn %s\n", i, call)
	}
	b.WriteString("\t}\n\treturn 0\n}\n")
	return b.String()
}

func concreteMain(k, m int) string {
	var b strings.Builder
	b.WriteString("package main\n\nimport (\n\t\"fmt\"\n\n")
	for j := 0; j < k; j++ {
		fmt.Fprintf(&b, "\t\"fixture/client%d\"\n", j)
	}
	cls := make([]string, k)
	for j := range cls {
		cls[j] = fmt.Sprintf("client%d.Run", j)
	}
	fmt.Fprintf(&b, ")\n\nfunc main() {\n\tclients := []func(int, int) int{%s}\n", strings.Join(cls, ", "))
	fmt.Fprintf(&b, "\tfor j, c := range clients {\n\t\tfor i := 0; i < %d; i++ {\n\t\t\tfor x := -3; x <= 10; x++ {\n", m)
	b.WriteString("\t\t\t\tfmt.Println(j, i, x, c(i, x))\n\t\t\t}\n\t\t}\n\t}\n}\n")
	return b.String()
}
