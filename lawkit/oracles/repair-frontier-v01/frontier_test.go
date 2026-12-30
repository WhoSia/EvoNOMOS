package main

import (
	"encoding/json"
	"fmt"
	"math/rand"
	"os"
	"path/filepath"
	"testing"
)

func randSource(seed int64) *rand.Rand { return rand.New(rand.NewSource(seed)) }

func randomModel(n int, seed int64) *Model {
	rng := rand.New(rand.NewSource(seed))
	names := make([]string, n)
	for i := range names {
		names[i] = fmt.Sprintf("%d", i)
	}
	states := make(map[string]State, n)
	for _, s := range names {
		goals := []string{}
		if rng.Float64() < 0.12 {
			goals = []string{"g"}
		}
		states[s] = State{Safe: rng.Float64() > 0.08, Goals: goals}
	}
	owners := []string{"app", "app", "outside"}
	edges := make([]Edge, 0, 5*n)
	for i := 0; i < 5*n; i++ {
		edges = append(edges, Edge{
			From:  names[rng.Intn(n)],
			To:    names[rng.Intn(n)],
			Owner: owners[rng.Intn(len(owners))],
			Cost:  1 + rng.Intn(9),
		})
	}
	return &Model{
		States:        states,
		AllowedOwners: []string{"app"},
		AllowedSet:    map[string]bool{"app": true},
		Edges:         edges,
	}
}

// bellmanFordOracle is the independent distance oracle used by the Python tests.
func bellmanFordOracle(m *Model, goal string) map[string]*int {
	const inf = int(1) << 60
	d := map[string]int{}
	for s, st := range m.States {
		if !st.Safe {
			continue
		}
		if m.hasGoal(s, goal) {
			d[s] = 0
		} else {
			d[s] = inf
		}
	}
	for range m.States {
		old := make(map[string]int, len(d))
		for s, v := range d {
			old[s] = v
		}
		for _, e := range m.Edges {
			if !m.States[e.From].Safe || !m.States[e.To].Safe || !m.AllowedSet[e.Owner] {
				continue
			}
			if old[e.To] < inf && e.Cost+old[e.To] < d[e.From] {
				d[e.From] = e.Cost + old[e.To]
			}
		}
		changed := false
		for s := range d {
			if d[s] != old[s] {
				changed = true
			}
		}
		if !changed {
			break
		}
	}
	out := make(map[string]*int, len(d))
	for s, v := range d {
		if v >= inf {
			out[s] = nil
		} else {
			out[s] = intPtr(v)
		}
	}
	return out
}

func TestFrontierOracleRandom(t *testing.T) {
	checks := 0
	for seed := 0; seed < 120; seed++ {
		n := 2 + seed%19
		m := randomModel(n, int64(seed))
		g := buildGraph(m)
		res := Frontier(g, "g")
		if err := Verify(g, "g", res); err != nil {
			t.Fatalf("seed %d verify: %v", seed, err)
		}
		want := bellmanFordOracle(m, "g")
		if len(want) != len(res) {
			t.Fatalf("seed %d state count mismatch", seed)
		}
		for s, w := range want {
			r, ok := res[s]
			if !ok {
				t.Fatalf("seed %d missing state %s", seed, s)
			}
			if (w == nil) != (r.Cost == nil) || (w != nil && *w != *r.Cost) {
				t.Fatalf("seed %d state %s: got %v want %v", seed, s, r.Cost, w)
			}
		}
		checks += len(res)
	}
	if checks == 0 {
		t.Fatal("no states checked")
	}
}

func TestFrontierCertificateMutations(t *testing.T) {
	fixture, err := os.ReadFile(filepath.Join("..", "..", "fixtures", "repair_frontier_example.json"))
	if err != nil {
		t.Fatal(err)
	}
	m, err := parseModel(fixture)
	if err != nil {
		t.Fatal(err)
	}
	g := buildGraph(m)
	good := Frontier(g, "feature")
	if err := Verify(g, "feature", good); err != nil {
		t.Fatal(err)
	}
	mutations := []struct {
		state string
		cost  *int
		next  *int
	}{
		{"start", intPtr(1), intPtr(2)},
		{"local", nil, nil},
		{"done", intPtr(1), nil},
	}
	for _, mu := range mutations {
		bad := make(map[string]FrontierRow, len(good))
		for k, v := range good {
			bad[k] = v
		}
		bad[mu.state] = FrontierRow{Cost: mu.cost, NextEdge: mu.next}
		if err := Verify(g, "feature", bad); err == nil {
			t.Fatalf("mutation on %s accepted", mu.state)
		}
	}
	bad := bad0(good)
	delete(bad, "start")
	if err := Verify(g, "feature", bad); err == nil {
		t.Fatalf("missing state accepted")
	}
}

func bad0(src map[string]FrontierRow) map[string]FrontierRow {
	out := make(map[string]FrontierRow, len(src))
	for k, v := range src {
		out[k] = v
	}
	return out
}

func TestModelValidationErrors(t *testing.T) {
	base := `{"states":{"a":{"safe":true,"goals":[]},"b":{"safe":true,"goals":["g"]}},"allowed_owners":["app"],"edges":[["a","b","app",1]]}`
	if _, err := parseModel([]byte(base)); err != nil {
		t.Fatalf("base model rejected: %v", err)
	}
	clone := func() map[string]any {
		var c map[string]any
		_ = json.Unmarshal([]byte(base), &c)
		return c
	}
	cases := map[string]func(map[string]any){
		"empty-states":      func(m map[string]any) { m["states"] = map[string]any{} },
		"safe-not-bool":     func(m map[string]any) { m["states"].(map[string]any)["a"].(map[string]any)["safe"] = 1 },
		"goal-not-string":   func(m map[string]any) { m["states"].(map[string]any)["a"].(map[string]any)["goals"] = []any{1} },
		"owners-not-list":   func(m map[string]any) { m["allowed_owners"] = "app" },
		"edge-unknown":      func(m map[string]any) { m["edges"] = []any{[]any{"a", "zz", "app", 1}} },
		"edge-zero-cost":    func(m map[string]any) { m["edges"] = []any{[]any{"a", "b", "app", 0}} },
		"edge-float-cost":   func(m map[string]any) { m["edges"] = []any{[]any{"a", "b", "app", 1.5}} },
		"edge-bool-cost":    func(m map[string]any) { m["edges"] = []any{[]any{"a", "b", "app", true}} },
		"edge-short":        func(m map[string]any) { m["edges"] = []any{[]any{"a", "b", "app"}} },
		"edge-bad-owner":    func(m map[string]any) { m["edges"] = []any{[]any{"a", "b", 7, 1}} },
		"missing-goals-key": func(m map[string]any) { delete(m["states"].(map[string]any)["a"].(map[string]any), "goals") },
	}
	for name, mutate := range cases {
		model := clone()
		mutate(model)
		b, _ := json.Marshal(model)
		if _, err := parseModel(b); err == nil {
			t.Fatalf("%s: invalid model accepted", name)
		}
	}
	// Unsafe endpoints and non-allowed owners are filtered, not errors.
	filter := `{"states":{"a":{"safe":true,"goals":[]},"b":{"safe":false,"goals":["g"]},"c":{"safe":true,"goals":["g"]}},"allowed_owners":["app"],"edges":[["a","b","app",1],["a","c","other",1],["a","c","app",2]]}`
	m2, err := parseModel([]byte(filter))
	if err != nil {
		t.Fatal(err)
	}
	g := buildGraph(m2)
	res := Frontier(g, "g")
	if res["a"].Cost == nil || *res["a"].Cost != 2 {
		t.Fatalf("filtered edge handling wrong: %+v", res["a"])
	}
	if _, ok := res["b"]; ok {
		t.Fatalf("unsafe state must not appear in frontier")
	}
}

func BenchmarkFrontierChi(b *testing.B) {
	// Recorded P42 finite graph: 96 states, 3 layers, 5 bit edits plus layer edges.
	states := map[string]State{}
	edges := []Edge{}
	for z := 0; z < 3; z++ {
		for t := 0; t < 32; t++ {
			u := fmt.Sprintf("%d", t+32*z)
			goals := []string{}
			if t&12 == 12 {
				goals = append(goals, "CD")
			}
			if t&4 != 0 && z == 1 {
				goals = append(goals, "EC")
			}
			if t&8 != 0 && z == 2 {
				goals = append(goals, "FD")
			}
			states[u] = State{Safe: true, Goals: goals}
			for bit := 0; bit < 5; bit++ {
				if t&(1<<bit) == 0 {
					edges = append(edges, Edge{From: u, To: fmt.Sprintf("%d", (t|(1<<bit))+32*z), Owner: "app", Cost: 1})
				}
			}
			if z == 0 {
				edges = append(edges, Edge{From: u, To: fmt.Sprintf("%d", t+32), Owner: "app", Cost: 1})
				edges = append(edges, Edge{From: u, To: fmt.Sprintf("%d", t+64), Owner: "app", Cost: 1})
			}
		}
	}
	m := &Model{States: states, AllowedOwners: []string{"app"}, AllowedSet: map[string]bool{"app": true}, Edges: edges}
	g := buildGraph(m)
	b.ResetTimer()
	for i := 0; i < b.N; i++ {
		res := Frontier(g, "EC")
		if err := Verify(g, "EC", res); err != nil {
			b.Fatal(err)
		}
	}
}
