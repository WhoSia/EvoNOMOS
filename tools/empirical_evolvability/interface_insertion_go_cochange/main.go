package main

import (
	"encoding/json"
	"fmt"
	"math"
	"os"
	"path/filepath"
	"runtime"
	"strings"
	"time"
)

// moduleBase derives the repository's Go import path prefix from origin.
func moduleBase(repo string) (string, error) {
	url, err := git(repo, "remote", "get-url", "origin")
	if err != nil {
		return "", err
	}
	u := strings.TrimSuffix(strings.TrimSpace(url), ".git")
	for _, prefix := range []string{"git@github.com:", "https://github.com/", "http://github.com/"} {
		u = strings.TrimPrefix(u, prefix)
	}
	if !strings.Contains(u, "/") {
		return "", fmt.Errorf("cannot derive module path from %q", url)
	}
	return "github.com/" + u, nil
}

func main() {
	repos := os.Args[1:]
	if len(repos) == 0 {
		fmt.Fprintln(os.Stderr, "usage: interface_insertion_go_cochange REPO_DIR [REPO_DIR ...]")
		os.Exit(2)
	}
	t0 := time.Now()
	var per []map[string]any
	var all []*Intervention
	for _, repo := range repos {
		name := filepath.Base(strings.TrimRight(repo, "/"))
		base, err := moduleBase(repo)
		if err != nil {
			fmt.Fprintln(os.Stderr, err)
			os.Exit(1)
		}
		blobs, err := NewBlobs(repo)
		if err != nil {
			fmt.Fprintln(os.Stderr, err)
			os.Exit(1)
		}
		hist, err := History(repo)
		if err != nil {
			fmt.Fprintln(os.Stderr, err)
			os.Exit(1)
		}
		ivs, err := Detect(repo, name, base, blobs, hist)
		if err != nil {
			fmt.Fprintln(os.Stderr, err)
			os.Exit(1)
		}
		for _, iv := range ivs {
			FillWindows(repo, blobs, hist, iv)
		}
		all = append(all, ivs...)
		head, _ := git(repo, "rev-parse", "HEAD")
		per = append(per, map[string]any{"repo": name, "head": strings.TrimSpace(head),
			"commits": len(hist), "interventions": len(ivs)})
		blobs.Close()
	}
	s := analyze(all)
	s["seconds"] = math.Round(time.Since(t0).Seconds()*100) / 100
	s["go"] = runtime.Version()
	s["seed"], s["window"], s["bootstrap"] = seed, window, bootN
	enc := json.NewEncoder(os.Stdout)
	enc.SetEscapeHTML(false)
	if err := enc.Encode(map[string]any{"summary": s, "repos": per, "interventions": all}); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
