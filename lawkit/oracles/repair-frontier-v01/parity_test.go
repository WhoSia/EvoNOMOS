package main

import (
	"bytes"
	"encoding/json"
	"os"
	"path/filepath"
	"testing"
)

type parityFrontierCase struct {
	Name     string          `json:"name"`
	Model    string          `json:"model"`
	Goal     string          `json:"goal"`
	Expected json.RawMessage `json:"expected"`
}

type parityPermissionsCase struct {
	Name       string          `json:"name"`
	Model      string          `json:"model"`
	Start      string          `json:"start"`
	Goal       string          `json:"goal"`
	Candidates []string        `json:"candidates"`
	Expected   json.RawMessage `json:"expected"`
}

type parityBudgetCase struct {
	Name       string          `json:"name"`
	Model      string          `json:"model"`
	Start      string          `json:"start"`
	Goal       string          `json:"goal"`
	Candidates []string        `json:"candidates"`
	Budget     int             `json:"budget"`
	Expected   json.RawMessage `json:"expected"`
}

type parityFile struct {
	Models      map[string]json.RawMessage `json:"models"`
	Frontier    []parityFrontierCase       `json:"frontier"`
	Permissions []parityPermissionsCase    `json:"permissions"`
	Budget      []parityBudgetCase         `json:"budget"`
}

func loadParity(t *testing.T) parityFile {
	t.Helper()
	data, err := os.ReadFile(filepath.Join("testdata", "parity_vectors.json"))
	if err != nil {
		t.Fatal(err)
	}
	var p parityFile
	if err := json.Unmarshal(data, &p); err != nil {
		t.Fatal(err)
	}
	return p
}

// canonical re-marshals JSON so map key order and whitespace do not matter.
func canonical(t *testing.T, data []byte) string {
	t.Helper()
	var v any
	if err := json.Unmarshal(data, &v); err != nil {
		t.Fatalf("canonical: %v", err)
	}
	b, err := json.Marshal(v)
	if err != nil {
		t.Fatal(err)
	}
	return string(b)
}

func marshal(t *testing.T, v any) []byte {
	t.Helper()
	b, err := json.Marshal(v)
	if err != nil {
		t.Fatal(err)
	}
	return b
}

// TestParityVectors compares the Go solvers with outputs produced by the
// Python LawKit reference implementation on 15 models and 76 queries.
func TestParityVectors(t *testing.T) {
	p := loadParity(t)
	models := make(map[string]*Model, len(p.Models))
	for name, raw := range p.Models {
		m, err := parseModel(raw)
		if err != nil {
			t.Fatalf("model %s: %v", name, err)
		}
		models[name] = m
	}
	for _, c := range p.Frontier {
		m := models[c.Model]
		g := buildGraph(m)
		res := Frontier(g, c.Goal)
		if err := Verify(g, c.Goal, res); err != nil {
			t.Fatalf("frontier %s verify: %v", c.Name, err)
		}
		got := marshal(t, frontierOutput{Goal: c.Goal, Scope: frontierScope, States: res})
		if canonical(t, got) != canonical(t, c.Expected) {
			t.Fatalf("frontier parity mismatch: %s", c.Name)
		}
	}
	for _, c := range p.Permissions {
		rows, err := Options(models[c.Model], c.Start, c.Goal, c.Candidates)
		if err != nil {
			t.Fatalf("permissions %s: %v", c.Name, err)
		}
		got := marshal(t, permissionsOutput{Scope: permissionsScope, Options: rows})
		if canonical(t, got) != canonical(t, c.Expected) {
			t.Fatalf("permissions parity mismatch: %s", c.Name)
		}
	}
	for _, c := range p.Budget {
		row, err := Best(models[c.Model], c.Start, c.Goal, c.Candidates, c.Budget, true)
		if err != nil {
			t.Fatalf("budget %s: %v", c.Name, err)
		}
		got := marshal(t, budgetOutput{Scope: budgetScope, Option: row})
		if canonical(t, got) != canonical(t, c.Expected) {
			t.Fatalf("budget parity mismatch: %s", c.Name)
		}
	}
	if len(p.Frontier) != 31 || len(p.Permissions) != 12 || len(p.Budget) != 33 {
		t.Fatalf("unexpected parity vector counts: %d/%d/%d", len(p.Frontier), len(p.Permissions), len(p.Budget))
	}
}

func TestCLIExampleGoldens(t *testing.T) {
	fixture := filepath.Join("..", "..", "fixtures", "repair_frontier_example.json")
	cases := []struct {
		name string
		args []string
		gold string
	}{
		{"frontier", []string{"frontier", fixture, "feature"}, "example_frontier.json"},
		{"permissions", []string{"permissions", fixture, "start", "feature", "--candidate-owner", "upstream"}, "example_permissions.json"},
		{"budget", []string{"budget", fixture, "start", "feature", "--candidate-owner", "upstream", "--max-additional-owners", "1"}, "example_budget.json"},
	}
	for _, c := range cases {
		var out bytes.Buffer
		if err := run(c.args, &out); err != nil {
			t.Fatalf("%s: %v", c.name, err)
		}
		want, err := os.ReadFile(filepath.Join("testdata", c.gold))
		if err != nil {
			t.Fatal(err)
		}
		if out.String() != string(want) {
			t.Fatalf("%s CLI output differs from Python golden\n got: %s\nwant: %s", c.name, out.String(), want)
		}
	}
}

func TestCLIErrors(t *testing.T) {
	fixture := filepath.Join("..", "..", "fixtures", "repair_frontier_example.json")
	var out bytes.Buffer
	bad := [][]string{
		{},
		{"unknown"},
		{"frontier", fixture},
		{"budget", fixture, "start", "feature", "--candidate-owner", "upstream"},
		{"budget", fixture, "start", "feature", "--max-additional-owners", "-1"},
		{"budget", fixture, "start", "feature", "--max-additional-owners", "x"},
		{"permissions", fixture, "broken", "feature"},
		{"frontier", "does-not-exist.json", "feature"},
	}
	for _, args := range bad {
		if err := run(args, &out); err == nil {
			t.Fatalf("expected error for args %v", args)
		}
	}
}
