package main

import (
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"testing"
)

func sh(t *testing.T, repo string, args ...string) string {
	t.Helper()
	cmd := exec.Command("git", append([]string{"-C", repo}, args...)...)
	out, err := cmd.CombinedOutput()
	if err != nil {
		t.Fatalf("git %v: %v\n%s", args, err, out)
	}
	return string(out)
}

func commitFiles(t *testing.T, repo, msg string, files map[string]string) string {
	t.Helper()
	for name, text := range files {
		p := filepath.Join(repo, name)
		if err := os.MkdirAll(filepath.Dir(p), 0o755); err != nil {
			t.Fatal(err)
		}
		if err := os.WriteFile(p, []byte(text), 0o644); err != nil {
			t.Fatal(err)
		}
	}
	sh(t, repo, "add", "-A")
	sh(t, repo, "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false",
		"commit", "-qm", msg)
	return strings.TrimSpace(sh(t, repo, "rev-parse", "HEAD"))
}

func newRepo(t *testing.T) string {
	t.Helper()
	repo := t.TempDir()
	sh(t, repo, "init", "-q")
	sh(t, repo, "remote", "add", "origin", "https://github.com/example/t.git")
	return repo
}

func TestIsGoSource(t *testing.T) {
	yes := []string{"a.go", "pkg/x.go", "cmd/tool/main.go"}
	no := []string{"a_test.go", "pkg/x_test.go", "testdata/x.go", "vendor/x/y.go", "a.py", ".x/y.go"}
	for _, p := range yes {
		if !isGoSource(p) {
			t.Errorf("%s should count", p)
		}
	}
	for _, p := range no {
		if isGoSource(p) {
			t.Errorf("%s should not count", p)
		}
	}
	if pkgDir("pkg/x.go") != "pkg" || pkgDir("x.go") != "." {
		t.Error("pkgDir")
	}
}
