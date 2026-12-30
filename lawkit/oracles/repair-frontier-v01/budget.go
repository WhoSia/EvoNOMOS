package main

import (
	"container/heap"
	"fmt"
)

// BudgetOption is one minimum-cost repair under an additional-owner budget.
type BudgetOption struct {
	Cost             int      `json:"cost"`
	AdditionalOwners []string `json:"additional_owners"`
	Edges            []int    `json:"edges"`
}

type liftedState struct {
	state string
	mask  uint64
}

type budgetItem struct {
	f     int
	neg   int // -cost, reproducing Python tuple ordering (f, -cost, state, mask)
	state string
	mask  uint64
}

type budgetHeap []budgetItem

func (h budgetHeap) Len() int { return len(h) }
func (h budgetHeap) Less(i, j int) bool {
	if h[i].f != h[j].f {
		return h[i].f < h[j].f
	}
	if h[i].neg != h[j].neg {
		return h[i].neg < h[j].neg
	}
	if h[i].state != h[j].state {
		return h[i].state < h[j].state
	}
	return h[i].mask < h[j].mask
}
func (h budgetHeap) Swap(i, j int) { h[i], h[j] = h[j], h[i] }
func (h *budgetHeap) Push(x any)   { *h = append(*h, x.(budgetItem)) }
func (h *budgetHeap) Pop() any {
	old := *h
	n := len(old)
	item := old[n-1]
	*h = old[:n-1]
	return item
}

type budgetParent struct {
	prev      liftedState
	edgeIndex int
}

// Best finds one exact minimum-cost repair with at most budget distinct extra owners.
// heuristic enables the admissible reverse-distance heuristic; false gives lifted Dijkstra.
func Best(m *Model, start, goal string, candidates []string, budget int, heuristic bool) (*BudgetOption, error) {
	if err := validateModel(m); err != nil {
		return nil, err
	}
	if budget < 0 {
		return nil, fmt.Errorf("budget must be a nonnegative integer")
	}
	names := extraOwnerNames(candidates, m)
	if len(names) > 63 {
		return nil, fmt.Errorf("at most 63 additional owners supported")
	}
	extended := withOwners(m, names)
	g := buildGraph(extended)
	if _, ok := g.Forward[start]; !ok {
		return nil, fmt.Errorf("start must be a declared safe state")
	}
	bitsOf := make(map[string]uint64, len(names))
	for i, n := range names {
		bitsOf[n] = 1 << uint(i)
	}
	h := make(map[string]*int, len(g.Safe))
	if heuristic {
		fr := Frontier(g, goal)
		for _, s := range g.Safe {
			row := fr[s]
			if row.Cost != nil {
				h[s] = intPtr(*row.Cost)
			} else {
				h[s] = nil
			}
		}
	} else {
		for _, s := range g.Safe {
			h[s] = intPtr(0)
		}
	}
	if h[start] == nil {
		return nil, nil
	}
	initial := liftedState{state: start, mask: 0}
	distance := map[liftedState]int{initial: 0}
	parent := map[liftedState]budgetParent{}
	queue := &budgetHeap{{f: *h[start], neg: 0, state: start, mask: 0}}
	heap.Init(queue)
	for queue.Len() > 0 {
		item := heap.Pop(queue).(budgetItem)
		cost := -item.neg
		key := liftedState{state: item.state, mask: item.mask}
		if d, ok := distance[key]; !ok || d != cost {
			continue
		}
		if extended.hasGoal(item.state, goal) {
			path := make([]int, 0)
			k := key
			for k != initial {
				p := parent[k]
				path = append(path, p.edgeIndex)
				k = p.prev
			}
			edges := make([]int, len(path))
			for i := range path {
				edges[i] = path[len(path)-1-i]
			}
			return &BudgetOption{
				Cost:             cost,
				AdditionalOwners: additionalNames(names, bitsOf, item.mask),
				Edges:            edges,
			}, nil
		}
		for _, a := range g.Forward[item.state] {
			owner := extended.Edges[a.Index].Owner
			newMask := item.mask | bitsOf[owner]
			if popMaskCount(newMask) > budget {
				continue
			}
			if h[a.To] == nil {
				continue
			}
			nxt := liftedState{state: a.To, mask: newMask}
			alt := cost + a.Cost
			old, seen := distance[nxt]
			if !seen || alt < old {
				distance[nxt] = alt
				parent[nxt] = budgetParent{prev: key, edgeIndex: a.Index}
				heap.Push(queue, budgetItem{f: alt + *h[a.To], neg: -alt, state: a.To, mask: newMask})
			}
		}
	}
	return nil, nil
}
