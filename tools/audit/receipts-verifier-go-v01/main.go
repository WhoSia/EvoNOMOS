package main

import (
	"encoding/json"
	"flag"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"strings"
)

func loadBundle(root string) (*Bundle, []byte, error) {
	path := filepath.Join(root, "tools", "empirical_evolvability", "audit08_results.json")
	data, err := os.ReadFile(path)
	if err != nil {
		return nil, nil, err
	}
	var b Bundle
	if err := json.Unmarshal(data, &b); err != nil {
		return nil, nil, err
	}
	return &b, data, nil
}

// selfTest re-validates five corrupted copies and requires every corruption to fail.
func selfTest(root string, requireInputs bool) (*Result, error) {
	_, raw, err := loadBundle(root)
	if err != nil {
		return nil, err
	}
	corruptions := []struct {
		name   string
		mutate func(*Bundle)
	}{
		{"stdout", func(b *Bundle) { b.Results[0].Stdout += "X" }},
		{"coverage", func(b *Bundle) { b.Results = b.Results[:len(b.Results)-1] }},
		{"source", func(b *Bundle) { b.Results[0].GitBlob = strings.Repeat("0", 40) }},
		{"claim", func(b *Bundle) { b.Results[0].ClaimIDs = nil }},
		{"negative", func(b *Bundle) {
			for i := range b.Results {
				if b.Results[i].SourcePath == sourcePrefix+"clone_resource.go" {
					b.Results[i].ExitCode = 0
				}
			}
		}},
	}
	detected := 0
	for _, c := range corruptions {
		var b Bundle
		if err := json.Unmarshal(raw, &b); err != nil {
			return nil, err
		}
		c.mutate(&b)
		if _, err := Validate(&b, root, requireInputs); err != nil {
			detected++
		} else {
			return nil, fmt.Errorf("undetected corruption: %s", c.name)
		}
	}
	return &Result{NegativeControlsDetected: &detected}, nil
}

func run(args []string, stdout io.Writer) error {
	fs := flag.NewFlagSet("receipts-verifier-go-v01", flag.ContinueOnError)
	fs.SetOutput(os.Stderr)
	root := fs.String("root", "", "repository root (default: current directory)")
	requireInputs := fs.Bool("require-inputs", false, "fail when pinned external inputs are missing")
	doSelfTest := fs.Bool("self-test", false, "also check five negative controls")
	if err := fs.Parse(args); err != nil {
		return err
	}
	rootDir := *root
	if rootDir == "" {
		cwd, err := os.Getwd()
		if err != nil {
			return err
		}
		rootDir = cwd
	}
	bundle, _, err := loadBundle(rootDir)
	if err != nil {
		return err
	}
	result, err := Validate(bundle, rootDir, *requireInputs)
	if err != nil {
		return err
	}
	if *doSelfTest {
		neg, err := selfTest(rootDir, *requireInputs)
		if err != nil {
			return err
		}
		result.NegativeControlsDetected = neg.NegativeControlsDetected
	}
	out, err := json.MarshalIndent(result, "", "  ")
	if err != nil {
		return err
	}
	_, err = fmt.Fprintf(stdout, "%s\n", out)
	return err
}

func main() {
	if err := run(os.Args[1:], os.Stdout); err != nil {
		fmt.Fprintf(os.Stderr, "receipts-verifier-go-v01: error: %v\n", err)
		os.Exit(1)
	}
}
