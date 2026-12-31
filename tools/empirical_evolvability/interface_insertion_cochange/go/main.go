package main

import (
	"encoding/json"
	"fmt"
	"math"
	"os"
	"runtime"
	"strings"
	"time"
)

func repoName(repo string) string {
	r := strings.TrimRight(repo, "/")
	parts := strings.Split(r, "/")
	return parts[len(parts)-1]
}

// Usage: interface_insertion_cochange REPO_DIR [REPO_DIR ...] > result.json
func main() {
	repos := os.Args[1:]
	if len(repos) == 0 {
		fmt.Fprintln(os.Stderr, "usage: interface_insertion_cochange REPO_DIR [REPO_DIR ...]")
		os.Exit(2)
	}
	t0 := time.Now()
	per := []RepoEntry{}
	allIV := []*Intervention{}
	for _, repo := range repos {
		blobs, err := NewBlobs(repo)
		if err != nil {
			fmt.Fprintln(os.Stderr, err)
			os.Exit(1)
		}
		hist := history(repo)
		ivs := interventions(repo, blobs, hist)
		name := repoName(repo)
		for _, iv := range ivs {
			iv.Repo = name
			iv.Before = windowEvents(blobs, hist, iv, false)
			iv.After = windowEvents(blobs, hist, iv, true)
		}
		allIV = append(allIV, ivs...)
		head := strings.TrimSpace(git(repo, "rev-parse", "HEAD"))
		per = append(per, RepoEntry{Repo: name, Head: head, Commits: len(hist), Interventions: len(ivs)})
		blobs.Close()
	}
	s := analyze(allIV)
	secs := math.Round(time.Since(t0).Seconds()*100) / 100
	s.set("seconds", secs)
	s.set("go", runtime.Version())
	s.set("seed", seedBase)
	s.set("window", windowSize)
	s.set("bootstrap", bootReps)
	for _, iv := range allIV {
		iv.ControlSize = len(iv.Control)
		iv.Control = nil
	}
	enc := json.NewEncoder(os.Stdout)
	enc.SetEscapeHTML(false)
	enc.SetIndent("", " ")
	if err := enc.Encode(Output{Summary: s, Repos: per, Interventions: allIV}); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
