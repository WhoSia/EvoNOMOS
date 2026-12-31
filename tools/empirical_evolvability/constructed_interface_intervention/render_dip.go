package main

import (
	"fmt"
	"strings"
)

func dipContract(st state) string {
	if st.contract2 {
		return "package contract\n\ntype Service interface {\n\tCompute(x int, bias int) int\n}\n"
	}
	return "package contract\n\ntype Service interface {\n\tCompute(x int) int\n}\n"
}

func dipProvider(i int, st state) string {
	var b strings.Builder
	fmt.Fprintf(&b, "package prov%d\n\ntype Provider struct{}\n\n", i)
	if st.prep2[i] {
		b.WriteString("func prep(x, lo int) int {\n\tif x < lo {\n\t\treturn lo\n\t}\n\treturn x\n}\n\n")
	} else {
		b.WriteString("func prep(x int) int {\n\tif x < 0 {\n\t\treturn 0\n\t}\n\treturn x\n}\n\n")
	}
	args := "x"
	if st.prep2[i] {
		args = "x, 0"
	}
	if st.contract2 {
		fmt.Fprintf(&b, "func (Provider) Compute(x int, bias int) int {\n\treturn (prep(%s) * %d + bias) %% 97\n}\n", args, i+1)
	} else {
		fmt.Fprintf(&b, "func (Provider) Compute(x int) int {\n\treturn (prep(%s) * %d) %% 97\n}\n", args, i+1)
	}
	return b.String()
}

func dipClient(j int, st state) string {
	if st.contract2 {
		return fmt.Sprintf("package client%d\n\nimport \"fixture/contract\"\n\nfunc Run(s contract.Service, x int) int {\n\treturn s.Compute(x, 0)\n}\n", j)
	}
	return fmt.Sprintf("package client%d\n\nimport \"fixture/contract\"\n\nfunc Run(s contract.Service, x int) int {\n\treturn s.Compute(x)\n}\n", j)
}

func dipMain(k, m int) string {
	var b strings.Builder
	b.WriteString("package main\n\nimport (\n\t\"fmt\"\n\n")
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
	fmt.Fprintf(&b, "\tservices := []contract.Service{%s}\n", strings.Join(svcs, ", "))
	cls := make([]string, k)
	for j := range cls {
		cls[j] = fmt.Sprintf("client%d.Run", j)
	}
	fmt.Fprintf(&b, "\tclients := []func(contract.Service, int) int{%s}\n", strings.Join(cls, ", "))
	fmt.Fprintf(&b, "\tfor j, c := range clients {\n\t\tfor i := 0; i < %d; i++ {\n\t\t\tfor x := -3; x <= 10; x++ {\n", m)
	b.WriteString("\t\t\t\tfmt.Println(j, i, x, c(services[i], x))\n\t\t\t}\n\t\t}\n\t}\n}\n")
	return b.String()
}
