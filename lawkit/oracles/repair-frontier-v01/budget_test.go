package main

import (
	"testing"
)

func checkBudgetPath(t *testing.T, m *Model, start, goal string, candidates []string, budget int, row *BudgetOption) {
	t.Helper()
	cur, cost := start, 0
	used := map[string]bool{}
	for _, i := range row.Edges {
		e := m.Edges[i]
		if e.From != cur || !m.States[e.To].Safe {
			t.Fatalf("invalid budget path edge %d at %s", i, cur)
		}
		cur = e.To
		cost += e.Cost
		if !m.AllowedSet[e.Owner] {
			used[e.Owner] = true
		}
	}
	if !m.hasGoal(cur, goal) || cost != row.Cost {
		t.Fatalf("budget path goal/cost mismatch")
	}
	if len(used) != len(row.AdditionalOwners) || len(used) > budget {
		t.Fatalf("budget owner count mismatch: used=%d listed=%d budget=%d", len(used), len(row.AdditionalOwners), budget)
	}
	for _, o := range row.AdditionalOwners {
		if !used[o] {
			t.Fatalf("extra owner %s not on path", o)
		}
	}
}

func TestBudgetOracleRandom(t *testing.T) {
	queries := 0
	for seed := 0; seed < 30; seed++ {
		n := 4 + seed%9
		k := seed % 4
		m, names := knapsackFixture(n, k, int64(seed))
		rows, err := Options(m, "0", "g", names)
		if err != nil {
			t.Fatal(err)
		}
		for b := 0; b <= k+1; b++ {
			expected := -1
			for _, row := range rows {
				if len(row.AdditionalOwners) <= b && (expected < 0 || row.Cost < expected) {
					expected = row.Cost
				}
			}
			for _, heuristic := range []bool{true, false} {
				got, err := Best(m, "0", "g", names, b, heuristic)
				if err != nil {
					t.Fatalf("seed %d b=%d: %v", seed, b, err)
				}
				if expected < 0 {
					if got != nil {
						t.Fatalf("seed %d b=%d: expected unreachable, got %+v", seed, b, got)
					}
					continue
				}
				if got == nil || got.Cost != expected {
					t.Fatalf("seed %d b=%d heuristic=%v: got %+v want cost %d", seed, b, heuristic, got, expected)
				}
				checkBudgetPath(t, m, "0", "g", names, b, got)
			}
			queries++
		}
	}
	if queries == 0 {
		t.Fatal("no queries")
	}
}

func TestBudgetAntichainAndBoundaries(t *testing.T) {
	for _, k := range []int{0, 1, 4, 8} {
		m, names := stressFixture(k)
		for b := 0; b <= k+1; b++ {
			want := 2*k - min(k, b)
			for _, heuristic := range []bool{true, false} {
				row, err := Best(m, "0", "g", names, b, heuristic)
				if err != nil {
					t.Fatal(err)
				}
				if row == nil || row.Cost != want {
					t.Fatalf("stress k=%d b=%d heuristic=%v: got %+v want %d", k, b, heuristic, row, want)
				}
				checkBudgetPath(t, m, "0", "g", names, b, row)
			}
		}
	}
	m, names := stressFixture(2)
	if row, err := Best(m, "0", "absent", names, 2, true); err != nil || row != nil {
		t.Fatalf("absent goal must be nil option: %+v err=%v", row, err)
	}
	if row, err := Best(m, "2", "g", names, 0, true); err != nil || row == nil || row.Cost != 0 {
		t.Fatalf("start==goal must be zero cost: %+v err=%v", row, err)
	}
	if _, err := Best(m, "0", "g", names, -1, true); err == nil {
		t.Fatal("negative budget accepted")
	}
	if _, err := Best(m, "9", "g", names, 0, true); err == nil {
		t.Fatal("unsafe start accepted")
	}
}

func min(a, b int) int {
	if a < b {
		return a
	}
	return b
}
