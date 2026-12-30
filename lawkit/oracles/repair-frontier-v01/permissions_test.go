package main

import (
	"container/heap"
	"fmt"
	"sort"
	"testing"
)

type intItem struct {
	cost  int
	state string
}

type intHeap []intItem

func (h intHeap) Len() int { return len(h) }
func (h intHeap) Less(i, j int) bool {
	if h[i].cost != h[j].cost {
		return h[i].cost < h[j].cost
	}
	return h[i].state < h[j].state
}
func (h intHeap) Swap(i, j int) { h[i], h[j] = h[j], h[i] }
func (h *intHeap) Push(x any)   { *h = append(*h, x.(intItem)) }
func (h *intHeap) Pop() any {
	old := *h
	n := len(old)
	item := old[n-1]
	*h = old[:n-1]
	return item
}

// knapsackFixture mirrors test_repair_permissions.fixture.
func knapsackFixture(n, k int, seed int64) (*Model, []string) {
	rng := randSource(seed)
	names := make([]string, k)
	for i := range names {
		names[i] = fmt.Sprintf("o%d", i)
	}
	states := make(map[string]State, n)
	for i := 0; i < n; i++ {
		goals := []string{}
		if i == n-1 {
			goals = []string{"g"}
		}
		states[fmt.Sprintf("%d", i)] = State{Safe: i == 0 || i == n-1 || rng.Float64() > 0.1, Goals: goals}
	}
	ownerPool := append([]string{"app", "app"}, append(names, "excluded")...)
	edges := make([]Edge, 0, 5*n)
	for i := 0; i < 5*n; i++ {
		edges = append(edges, Edge{
			From:  fmt.Sprintf("%d", rng.Intn(n)),
			To:    fmt.Sprintf("%d", rng.Intn(n)),
			Owner: ownerPool[rng.Intn(len(ownerPool))],
			Cost:  1 + rng.Intn(12),
		})
	}
	return &Model{States: states, AllowedOwners: []string{"app"}, AllowedSet: map[string]bool{"app": true}, Edges: edges}, names
}

// stressFixture: at each stage pay 2 with app or 1 with a distinct extra owner.
func stressFixture(k int) (*Model, []string) {
	names := make([]string, k)
	states := make(map[string]State, k+1)
	for i := 0; i <= k; i++ {
		goals := []string{}
		if i == k {
			goals = []string{"g"}
		}
		states[fmt.Sprintf("%d", i)] = State{Safe: true, Goals: goals}
	}
	edges := []Edge{}
	for i := 0; i < k; i++ {
		names[i] = fmt.Sprintf("o%d", i)
		edges = append(edges,
			Edge{From: fmt.Sprintf("%d", i), To: fmt.Sprintf("%d", i+1), Owner: "app", Cost: 2},
			Edge{From: fmt.Sprintf("%d", i), To: fmt.Sprintf("%d", i+1), Owner: names[i], Cost: 1})
	}
	return &Model{States: states, AllowedOwners: []string{"app"}, AllowedSet: map[string]bool{"app": true}, Edges: edges}, names
}

func dijkstraCost(m *Model, start, goal string) (int, bool) {
	g := buildGraph(m)
	dist := map[string]int{start: 0}
	queue := &intHeap{{cost: 0, state: start}}
	heap.Init(queue)
	for queue.Len() > 0 {
		item := heap.Pop(queue).(intItem)
		if d, ok := dist[item.state]; !ok || d != item.cost {
			continue
		}
		if m.hasGoal(item.state, goal) {
			return item.cost, true
		}
		for _, a := range g.Forward[item.state] {
			nd := item.cost + a.Cost
			if old, ok := dist[a.To]; !ok || nd < old {
				dist[a.To] = nd
				heap.Push(queue, intItem{cost: nd, state: a.To})
			}
		}
	}
	return 0, false
}

// subsetOracle enumerates every candidate-owner subset, then keeps the nondominated costs.
func subsetOracle(m *Model, start, goal string, candidates []string) map[uint64]int {
	names := extraOwnerNames(candidates, m)
	raw := map[uint64]int{}
	for mask := uint64(0); mask < uint64(1)<<uint(len(names)); mask++ {
		extra := []string{}
		for i, n := range names {
			if mask&(1<<uint(i)) != 0 {
				extra = append(extra, n)
			}
		}
		if c, ok := dijkstraCost(withOwners(m, extra), start, goal); ok {
			raw[mask] = c
		}
	}
	out := map[uint64]int{}
	for mask, cost := range raw {
		dominated := false
		for m2, c2 := range raw {
			if m2 != mask && m2&mask == m2 && c2 <= cost {
				dominated = true
				break
			}
		}
		if !dominated {
			out[mask] = cost
		}
	}
	return out
}

func optionMask(row PermOption, candidates []string, m *Model) uint64 {
	names := extraOwnerNames(candidates, m)
	idx := map[string]uint64{}
	for i, n := range names {
		idx[n] = 1 << uint(i)
	}
	var mask uint64
	for _, o := range row.AdditionalOwners {
		mask |= idx[o]
	}
	return mask
}

func checkOption(t *testing.T, m *Model, start, goal string, candidates []string, row PermOption) {
	t.Helper()
	cur, cost := start, 0
	used := map[string]bool{}
	for _, i := range row.Edges {
		if i < 0 || i >= len(m.Edges) {
			t.Fatalf("edge index out of range: %d", i)
		}
		e := m.Edges[i]
		if e.From != cur || !m.States[e.To].Safe {
			t.Fatalf("invalid path edge %d at state %s", i, cur)
		}
		cur = e.To
		cost += e.Cost
		if !m.AllowedSet[e.Owner] {
			used[e.Owner] = true
		}
	}
	if !m.hasGoal(cur, goal) {
		t.Fatalf("path does not reach goal %q (ended at %s)", goal, cur)
	}
	if cost != row.Cost {
		t.Fatalf("cost mismatch: path %d row %d", cost, row.Cost)
	}
	if len(used) != len(row.AdditionalOwners) {
		t.Fatalf("additional owners mismatch")
	}
	cand := map[string]bool{}
	for _, c := range candidates {
		cand[c] = true
	}
	for _, o := range row.AdditionalOwners {
		if !used[o] || !cand[o] {
			t.Fatalf("unexpected additional owner %s", o)
		}
	}
}

func TestPermissionsOracleRandom(t *testing.T) {
	for seed := 0; seed < 30; seed++ {
		n := 4 + seed%9
		k := seed % 4
		m, names := knapsackFixture(n, k, int64(seed))
		rows, err := Options(m, "0", "g", names)
		if err != nil {
			t.Fatalf("seed %d: %v", seed, err)
		}
		want := subsetOracle(m, "0", "g", names)
		if len(rows) != len(want) {
			t.Fatalf("seed %d: option count %d want %d", seed, len(rows), len(want))
		}
		seen := map[uint64]int{}
		for _, row := range rows {
			checkOption(t, m, "0", "g", names, row)
			mask := optionMask(row, names, m)
			if _, dup := seen[mask]; dup {
				t.Fatalf("seed %d: duplicate option mask %d", seed, mask)
			}
			seen[mask] = row.Cost
			if c, ok := want[mask]; !ok || c != row.Cost {
				t.Fatalf("seed %d: option mask %d cost %d, want %d (ok=%v)", seed, mask, row.Cost, c, ok)
			}
		}
		// Sorted by (cost, mask).
		sorted := sort.SliceIsSorted(rows, func(i, j int) bool {
			if rows[i].Cost != rows[j].Cost {
				return rows[i].Cost < rows[j].Cost
			}
			return optionMask(rows[i], names, m) < optionMask(rows[j], names, m)
		})
		if !sorted {
			t.Fatalf("seed %d: options not sorted by (cost, mask)", seed)
		}
	}
}

func TestPermissionsBoundariesAndAntichain(t *testing.T) {
	// Explicit boundary model from the Python tests.
	m := &Model{
		States: map[string]State{
			"s":   {Safe: true, Goals: []string{}},
			"g":   {Safe: true, Goals: []string{"g"}},
			"bad": {Safe: false, Goals: []string{}},
		},
		AllowedOwners: []string{"app"},
		AllowedSet:    map[string]bool{"app": true},
		Edges: []Edge{
			{From: "s", To: "g", Owner: "app", Cost: 9},
			{From: "s", To: "g", Owner: "a", Cost: 4},
			{From: "s", To: "g", Owner: "b", Cost: 2},
			{From: "s", To: "bad", Owner: "app", Cost: 1},
			{From: "bad", To: "g", Owner: "app", Cost: 1},
			{From: "s", To: "g", Owner: "excluded", Cost: 1},
		},
	}
	rows, err := Options(m, "s", "g", []string{"a", "b"})
	if err != nil {
		t.Fatal(err)
	}
	if len(rows) != 3 || rows[0].Cost != 2 || rows[0].AdditionalOwners[0] != "b" ||
		rows[1].Cost != 4 || rows[1].AdditionalOwners[0] != "a" || rows[2].Cost != 9 || len(rows[2].AdditionalOwners) != 0 {
		t.Fatalf("unexpected boundary options: %+v", rows)
	}
	// start == goal yields the empty zero-cost option.
	rows, err = Options(m, "g", "g", []string{"a"})
	if err != nil || len(rows) != 1 || rows[0].Cost != 0 || len(rows[0].Edges) != 0 || len(rows[0].AdditionalOwners) != 0 {
		t.Fatalf("start==goal wrong: %+v err=%v", rows, err)
	}
	// Absent goal yields an empty option list.
	rows, err = Options(m, "s", "missing", []string{"a"})
	if err != nil || len(rows) != 0 {
		t.Fatalf("absent goal wrong: %+v err=%v", rows, err)
	}
	if _, err := Options(m, "bad", "g", nil); err == nil {
		t.Fatal("unsafe start accepted")
	}
	// Antichain stress: 2^k nondominated options, cost 2k - |mask|.
	for _, k := range []int{0, 1, 4, 8} {
		sm, names := stressFixture(k)
		rows, err := Options(sm, "0", "g", names)
		if err != nil {
			t.Fatal(err)
		}
		if len(rows) != 1<<uint(k) {
			t.Fatalf("stress k=%d: options %d want %d", k, len(rows), 1<<uint(k))
		}
		for _, row := range rows {
			checkOption(t, sm, "0", "g", names, row)
			want := 2*k - len(row.AdditionalOwners)
			if row.Cost != want {
				t.Fatalf("stress k=%d: cost %d want %d", k, row.Cost, want)
			}
		}
	}
}
