package main

import (
	"os/exec"
	"strings"
)

// Change is one path change in a commit diff (status, old blob, new blob).
type Change struct {
	Status string
	Old    string
	New    string
}

// Commit is one first-parent non-merge commit with its non-test Go changes.
type Commit struct {
	Sha     string
	Parent  string
	Changes map[string]Change
	Dirs    map[string]bool
}

func git(repo string, args ...string) (string, error) {
	cmd := exec.Command("git", append([]string{"-C", repo}, args...)...)
	out, err := cmd.Output()
	return string(out), err
}

// isGoSource reports whether path is a non-test Go file the harness counts.
func isGoSource(path string) bool {
	if !strings.HasSuffix(path, ".go") || strings.HasSuffix(path, "_test.go") {
		return false
	}
	for _, part := range strings.Split(path, "/") {
		if part == "testdata" || part == "vendor" || strings.HasPrefix(part, ".") {
			return false
		}
	}
	return true
}

func pkgDir(path string) string {
	if i := strings.LastIndex(path, "/"); i >= 0 {
		return path[:i]
	}
	return "."
}

// History returns first-parent non-merge commits oldest first, root excluded,
// each carrying only its non-test Go source changes.
func History(repo string) ([]Commit, error) {
	out, err := git(repo, "log", "--first-parent", "--no-merges", "--reverse", "--no-renames",
		"--raw", "--no-abbrev", "--format=@%H %P", "HEAD")
	if err != nil {
		return nil, err
	}
	var commits []Commit
	for _, line := range strings.Split(out, "\n") {
		if strings.HasPrefix(line, "@") {
			f := strings.Fields(line[1:])
			c := Commit{Sha: f[0], Changes: map[string]Change{}, Dirs: map[string]bool{}}
			if len(f) > 1 {
				c.Parent = f[1]
			}
			commits = append(commits, c)
			continue
		}
		if !strings.HasPrefix(line, ":") || len(commits) == 0 {
			continue
		}
		meta, path, ok := strings.Cut(line, "\t")
		if !ok || !isGoSource(path) {
			continue
		}
		f := strings.Fields(meta)
		if len(f) < 5 {
			continue
		}
		c := &commits[len(commits)-1]
		c.Changes[path] = Change{Status: f[4], Old: f[2], New: f[3]}
		c.Dirs[pkgDir(path)] = true
	}
	kept := commits[:0]
	for _, c := range commits {
		if c.Parent != "" {
			kept = append(kept, c)
		}
	}
	return kept, nil
}
