package main

import (
	"fmt"
	"strings"
)

func overAdapter(j int, st state) string {
	if st.contract2 {
		return fmt.Sprintf("package adapter%d\n\nimport \"fixture/contract\"\n\ntype Adapter struct{ S contract.Service }\n\nfunc (a Adapter) Compute(x int, bias int) int {\n\treturn a.S.Compute(x, bias)\n}\n", j)
	}
	return fmt.Sprintf("package adapter%d\n\nimport \"fixture/contract\"\n\ntype Adapter struct{ S contract.Service }\n\nfunc (a Adapter) Compute(x int) int {\n\treturn a.S.Compute(x)\n}\n", j)
}

func overClient(j int, st state) string {
	if st.contract2 {
		return fmt.Sprintf("package client%d\n\nimport \"fixture/adapter%d\"\n\nfunc Run(a adapter%d.Adapter, x int) int {\n\treturn a.Compute(x, 0)\n}\n", j, j, j)
	}
	return fmt.Sprintf("package client%d\n\nimport \"fixture/adapter%d\"\n\nfunc Run(a adapter%d.Adapter, x int) int {\n\treturn a.Compute(x)\n}\n", j, j, j)
}

func overMain(k, m int) string {
	var b strings.Builder
	b.WriteString("package main\n\nimport (\n\t\"fmt\"\n\n")
	for j := 0; j < k; j++ {
		fmt.Fprintf(&b, "\t\"fixture/adapter%d\"\n", j)
	}
	for j := 0; j < k; j++ {
		fmt.Fprintf(&b, "\t\"fixture/client%d\"\n", j)
	}
	b.WriteString("\t\"fixture/contract\"\n")
	for i := 0; i < m; i++ {
		fmt.Fprintf(&b, "\t\"fixture/prov%d\"\n", i)
	}
	b.WriteString(")\n\nfunc main() {\n")
	svcs := make([]string, m)
	for i := range svcs {
		svcs[i] = fmt.Sprintf("prov%d.Provider{}", i)
	}
	fmt.Fprintf(&b, "\tps := []contract.Service{%s}\n", strings.Join(svcs, ", "))
	cls := make([]string, k)
	for j := range cls {
		cls[j] = fmt.Sprintf("func(s contract.Service, x int) int { return client%d.Run(adapter%d.Adapter{S: s}, x) }", j, j)
	}
	fmt.Fprintf(&b, "\tclients := []func(contract.Service, int) int{%s}\n", strings.Join(cls, ", "))
	fmt.Fprintf(&b, "\tfor j, c := range clients {\n\t\tfor i := 0; i < %d; i++ {\n\t\t\tfor x := -3; x <= 10; x++ {\n", m)
	b.WriteString("\t\t\t\tfmt.Println(j, i, x, c(ps[i], x))\n\t\t\t}\n\t\t}\n\t}\n}\n")
	return b.String()
}
