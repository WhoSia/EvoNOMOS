package main

import "strings"

type Change struct {
	Status byte
	Old    string
	New    string
}

type Commit struct {
	Sha     string
	Parent  string
	Changes map[string]Change
}

// history reads first-parent, no-merge commits oldest first with their raw changes.
func history(repo string) []Commit {
	out := git(repo, "log", "--first-parent", "--no-merges", "--reverse", "--no-renames",
		"--raw", "--no-abbrev", "--format=@%H %P", "HEAD")
	var commits []Commit
	cur := -1
	for _, line := range strings.Split(out, "\n") {
		if strings.HasPrefix(line, "@") {
			parts := strings.Fields(line[1:])
			parent := ""
			if len(parts) > 1 {
				parent = parts[1]
			}
			commits = append(commits, Commit{Sha: parts[0], Parent: parent, Changes: map[string]Change{}})
			cur = len(commits) - 1
		} else if strings.HasPrefix(line, ":") && cur >= 0 {
			meta, path, ok := strings.Cut(line, "\t")
			if !ok {
				continue
			}
			f := strings.Fields(meta)
			if len(f) < 5 {
				continue
			}
			commits[cur].Changes[path] = Change{Status: f[4][0], Old: f[2], New: f[3]}
		}
	}
	hist := []Commit{}
	for _, c := range commits {
		if c.Parent != "" {
			hist = append(hist, c)
		}
	}
	return hist
}
