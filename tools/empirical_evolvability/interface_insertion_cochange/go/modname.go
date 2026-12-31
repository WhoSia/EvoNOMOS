package main

import "strings"

func modname(path string) string {
	p := path
	if strings.HasPrefix(p, "src/") {
		p = p[4:]
	}
	p = strings.ReplaceAll(p, "/", ".")
	p = strings.TrimSuffix(p, ".py")
	p = strings.TrimSuffix(p, ".__init__")
	return p
}

func isTest(path string) bool {
	parts := strings.Split(path, "/")
	name := parts[len(parts)-1]
	for _, s := range parts[:len(parts)-1] {
		if s == "tests" || s == "test" || s == "testing" {
			return true
		}
	}
	return strings.HasPrefix(name, "test_") || strings.HasSuffix(name, "_test.py") || name == "conftest.py"
}

// absolute resolves a relative import's module name as K1.absolute does.
func absolute(cur string, isPkg bool, module string, level int) string {
	if level == 0 {
		return module
	}
	var base []string
	if isPkg {
		base = strings.Split(cur, ".")
	} else {
		parts := strings.Split(cur, ".")
		base = parts[:len(parts)-1]
	}
	if level > 1 {
		n := level - 1
		if n <= len(base) {
			base = base[:len(base)-n]
		} else {
			base = nil
		}
	}
	if module == "" {
		return strings.Join(base, ".")
	}
	return strings.Join(append(append([]string{}, base...), module), ".")
}
