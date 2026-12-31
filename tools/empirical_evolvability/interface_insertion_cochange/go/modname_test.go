package main

import "testing"

func TestModname(t *testing.T) {
	cases := map[string]string{
		"pkg/__init__.py":     "pkg",
		"src/pkg/mod.py":      "pkg.mod",
		"src/pkg/__init__.py": "pkg",
		"a/b/c.py":            "a.b.c",
	}
	for path, want := range cases {
		if got := modname(path); got != want {
			t.Errorf("modname(%q) = %q, want %q", path, got, want)
		}
	}
}

func TestIsTest(t *testing.T) {
	yes := []string{"tests/a.py", "pkg/test/x.py", "testing/a.py", "pkg/test_a.py",
		"pkg/a_test.py", "pkg/conftest.py"}
	no := []string{"pkg/testing_utils.py", "pkg/tests_helpers/x.py", "pkg/attest.py"}
	for _, p := range yes {
		if !isTest(p) {
			t.Errorf("isTest(%q) = false, want true", p)
		}
	}
	for _, p := range no {
		if isTest(p) {
			t.Errorf("isTest(%q) = true, want false", p)
		}
	}
}

func TestAbsolute(t *testing.T) {
	cases := []struct {
		cur    string
		isPkg  bool
		module string
		level  int
		want   string
	}{
		{"pkg.mod", false, "", 1, "pkg"},
		{"pkg.mod", false, "sub", 2, "sub"},
		{"pkg", true, "x", 1, "pkg.x"},
		{"pkg.mod", false, "", 3, ""},
		{"a.b.c", false, "d", 2, "a.d"},
		{"a.b", false, "m", 0, "m"},
	}
	for _, c := range cases {
		if got := absolute(c.cur, c.isPkg, c.module, c.level); got != c.want {
			t.Errorf("absolute(%q, %v, %q, %d) = %q, want %q", c.cur, c.isPkg, c.module, c.level, got, c.want)
		}
	}
}
