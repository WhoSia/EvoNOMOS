package main

import (
	"bytes"
	"encoding/json"
	"fmt"
	"regexp"
	"sort"
	"strconv"
)

// State is one declared node of the finite repair graph.
type State struct {
	Safe  bool
	Goals []string
}

// Edge is one declared edit transition [from, to, owner, cost].
type Edge struct {
	From, To, Owner string
	Cost            int
}

// Model is the validated JSON envelope shared by the three solvers.
type Model struct {
	States        map[string]State
	AllowedOwners []string
	AllowedSet    map[string]bool
	Edges         []Edge
}

// Arc is a permitted transition inside the safe subgraph.
type Arc struct {
	To    string
	Cost  int
	Index int
}

// Graph is the filtered safe subgraph: only safe endpoints and allowed owners.
type Graph struct {
	Model   *Model
	Safe    []string
	Forward map[string][]Arc
	Reverse map[string][]Arc
}

var integerLiteral = regexp.MustCompile(`^-?(0|[1-9][0-9]*)$`)

func object(v any, what string) (map[string]any, error) {
	m, ok := v.(map[string]any)
	if !ok {
		return nil, fmt.Errorf("%s must be an object", what)
	}
	return m, nil
}

func stringList(v any, what string) ([]string, error) {
	arr, ok := v.([]any)
	if !ok {
		return nil, fmt.Errorf("%s must be a list of strings", what)
	}
	out := make([]string, 0, len(arr))
	for _, item := range arr {
		s, ok := item.(string)
		if !ok {
			return nil, fmt.Errorf("%s must be a list of strings", what)
		}
		out = append(out, s)
	}
	return out, nil
}

func parseInt(v any) (int, bool) {
	n, ok := v.(json.Number)
	if !ok {
		return 0, false
	}
	// Python's json decoder yields float for decimals/exponents and
	// type(cost) is not int rejects them; only plain integer literals pass.
	if !integerLiteral.MatchString(n.String()) {
		return 0, false
	}
	i, err := strconv.ParseInt(n.String(), 10, 64)
	if err != nil {
		return 0, false
	}
	return int(i), true
}

// parseModel validates a declared repair envelope exactly like the Python reference.
func parseModel(data []byte) (*Model, error) {
	dec := json.NewDecoder(bytes.NewReader(data))
	dec.UseNumber()
	var root any
	if err := dec.Decode(&root); err != nil {
		return nil, err
	}
	obj, err := object(root, "model")
	if err != nil {
		return nil, err
	}
	rawStates, ok := obj["states"]
	if !ok {
		return nil, fmt.Errorf("missing states")
	}
	statesObj, err := object(rawStates, "states")
	if err != nil || len(statesObj) == 0 {
		return nil, fmt.Errorf("states must be a nonempty object")
	}
	states := make(map[string]State, len(statesObj))
	for name, raw := range statesObj {
		if name == "" {
			return nil, fmt.Errorf("state name and Boolean safe required")
		}
		stObj, err := object(raw, "state")
		if err != nil {
			return nil, err
		}
		safeVal, ok := stObj["safe"]
		if !ok {
			return nil, fmt.Errorf("state name and Boolean safe required")
		}
		safe, ok := safeVal.(bool)
		if !ok {
			return nil, fmt.Errorf("state name and Boolean safe required")
		}
		goalsVal, ok := stObj["goals"]
		if !ok {
			return nil, fmt.Errorf("goals must be strings")
		}
		goals, err := stringList(goalsVal, "goals")
		if err != nil {
			return nil, err
		}
		states[name] = State{Safe: safe, Goals: goals}
	}

	ownersVal, ok := obj["allowed_owners"]
	if !ok {
		return nil, fmt.Errorf("allowed_owners must be strings")
	}
	owners, err := stringList(ownersVal, "allowed_owners")
	if err != nil {
		return nil, err
	}
	allowedSet := make(map[string]bool, len(owners))
	for _, o := range owners {
		allowedSet[o] = true
	}

	edgesVal, ok := obj["edges"]
	if !ok {
		return nil, fmt.Errorf("edges must be a list")
	}
	edgesRaw, ok := edgesVal.([]any)
	if !ok {
		return nil, fmt.Errorf("edges must be a list")
	}
	edges := make([]Edge, 0, len(edgesRaw))
	for _, raw := range edgesRaw {
		parts, ok := raw.([]any)
		if !ok || len(parts) != 4 {
			return nil, fmt.Errorf("unknown state or invalid owner")
		}
		u, ok1 := parts[0].(string)
		v, ok2 := parts[1].(string)
		owner, ok3 := parts[2].(string)
		if !ok1 || !ok2 || !ok3 {
			return nil, fmt.Errorf("unknown state or invalid owner")
		}
		if _, ok := states[u]; !ok {
			return nil, fmt.Errorf("unknown state or invalid owner")
		}
		if _, ok := states[v]; !ok {
			return nil, fmt.Errorf("unknown state or invalid owner")
		}
		cost, ok := parseInt(parts[3])
		if !ok || cost <= 0 {
			return nil, fmt.Errorf("edge cost must be a positive integer")
		}
		edges = append(edges, Edge{From: u, To: v, Owner: owner, Cost: cost})
	}
	return &Model{States: states, AllowedOwners: owners, AllowedSet: allowedSet, Edges: edges}, nil
}

// validateModel re-checks the envelope invariants of an already parsed model.
func validateModel(m *Model) error {
	if m == nil || len(m.States) == 0 {
		return fmt.Errorf("states must be a nonempty object")
	}
	for name := range m.States {
		if name == "" {
			return fmt.Errorf("state name and Boolean safe required")
		}
	}
	for _, e := range m.Edges {
		if _, ok := m.States[e.From]; !ok {
			return fmt.Errorf("unknown state or invalid owner")
		}
		if _, ok := m.States[e.To]; !ok {
			return fmt.Errorf("unknown state or invalid owner")
		}
		if e.Cost <= 0 {
			return fmt.Errorf("edge cost must be a positive integer")
		}
	}
	return nil
}

// buildGraph keeps only edges whose endpoints are safe and whose owner is allowed.
func buildGraph(m *Model) *Graph {
	safe := make([]string, 0, len(m.States))
	for name, st := range m.States {
		if st.Safe {
			safe = append(safe, name)
		}
	}
	sort.Strings(safe)
	g := &Graph{
		Model:   m,
		Safe:    safe,
		Forward: make(map[string][]Arc, len(safe)),
		Reverse: make(map[string][]Arc, len(safe)),
	}
	for _, s := range safe {
		g.Forward[s] = []Arc{}
		g.Reverse[s] = []Arc{}
	}
	for i, e := range m.Edges {
		if !m.States[e.From].Safe || !m.States[e.To].Safe || !m.AllowedSet[e.Owner] {
			continue
		}
		g.Forward[e.From] = append(g.Forward[e.From], Arc{To: e.To, Cost: e.Cost, Index: i})
		g.Reverse[e.To] = append(g.Reverse[e.To], Arc{To: e.From, Cost: e.Cost, Index: i})
	}
	return g
}

// hasGoal reports whether the state declares the goal.
func (m *Model) hasGoal(state, goal string) bool {
	for _, g := range m.States[state].Goals {
		if g == goal {
			return true
		}
	}
	return false
}
