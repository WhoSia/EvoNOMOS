package main

import "fmt"

func render(arm string, k, m int, st state) map[string]string {
	files := map[string]string{}
	switch arm {
	case armConcrete:
		for i := 0; i < m; i++ {
			files[provPath(i)] = concreteProvider(i, st)
		}
		for j := 0; j < k; j++ {
			files[clientPath(j)] = concreteClient(j, m, st)
		}
		files["main.go"] = concreteMain(k, m)
	case armPlacebo:
		for i := 0; i < m; i++ {
			files[provPath(i)] = placeboProvider(i, st)
		}
		for j := 0; j < k; j++ {
			files[clientPath(j)] = placeboClient(j, m, st)
		}
		files["main.go"] = concreteMain(k, m)
	case armDip:
		files["contract/contract.go"] = dipContract(st)
		for i := 0; i < m; i++ {
			files[provPath(i)] = dipProvider(i, st)
		}
		for j := 0; j < k; j++ {
			files[clientPath(j)] = dipClient(j, st)
		}
		files["main.go"] = dipMain(k, m)
	case armOver:
		files["contract/contract.go"] = dipContract(st)
		for i := 0; i < m; i++ {
			files[provPath(i)] = dipProvider(i, st)
		}
		for j := 0; j < k; j++ {
			files[clientPath(j)] = overClient(j, st)
			files[adapterPath(j)] = overAdapter(j, st)
		}
		files["main.go"] = overMain(k, m)
	}
	return files
}

func provPath(i int) string    { return fmt.Sprintf("prov%d/prov.go", i) }
func clientPath(j int) string  { return fmt.Sprintf("client%d/client.go", j) }
func adapterPath(j int) string { return fmt.Sprintf("adapter%d/adapter.go", j) }
