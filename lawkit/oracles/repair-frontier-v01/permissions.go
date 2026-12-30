package main

import (
	"container/heap"
	"fmt"
	"math/bits"
	"sort"
)

// PermOption is one nondominated repair path under explicit hypothetical permissions.
type PermOption struct {
	AdditionalOwners []string `json:"additional_owners"`
	Cost             int      `json:"cost"`
	Edges            []int    `json:"edges"`
}

type permLabel struct {
	cost int
	path []int
}

type permItem struct {
	cost  int
	state string
	mask  uint64
}

type permHeap []permItem

func (h permHeap) Len() int { return len(h) }
func (h permHeap) Less(i, j int) bool {
	if h[i].cost != h[j].cost {
		return h[i].cost < h[j].cost
	}
	if h[i].state != h[j].state {
		return h[i].state < h[j].state
	}
	return h[i].mask < h[j].mask
}
func (h permHeap) Swap(i, j int) { h[i], h[j] = h[j], h[i] }
func (h *permHeap) Push(x any)   { *h = append(*h, x.(permItem)) }
func (h *permHeap) Pop() any {
	old := *h
	n := len(old)
	item := old[n-1]
	*h = old[:n-1]
	return item
}

// insert keeps only labels not dominated by a superset permission set at no greater cost.
func insert(labels map[uint64]permLabel, mask uint64, cost int, path []int) bool {
	for m, row := range labels {
		if m&mask == m && row.cost <= cost {
			return false
		}
	}
	for m, row := range labels {
		if m&mask == mask && row.cost >= cost {
			delete(labels, m)
		}
	}
	cp := make([]int, len(path))
	copy(cp, path)
	labels[mask] = permLabel{cost: cost, path: cp}
	return true
}

func additionalNames(names []string, bitsOf map[string]uint64, mask uint64) []string {
	out := make([]string, 0)
	for _, n := range names {
		if mask&bitsOf[n] != 0 {
			out = append(out, n)
		}
	}
	return out
}

// Options enumerates all nondominated repair options from start to goal when
// extra candidate owners are hypothetically permitted.
func Options(m *Model, start, goal string, candidates []string) ([]PermOption, error) {
	if err := validateModel(m); err != nil {
		return nil, err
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
	labels := make(map[string]map[uint64]permLabel, len(g.Safe))
	for _, s := range g.Safe {
		labels[s] = map[uint64]permLabel{}
	}
	labels[start][0] = permLabel{cost: 0, path: []int{}}
	targets := map[uint64]permLabel{}
	queue := &permHeap{{cost: 0, state: start, mask: 0}}
	heap.Init(queue)
	for queue.Len() > 0 {
		item := heap.Pop(queue).(permItem)
		row, ok := labels[item.state][item.mask]
		if !ok || row.cost != item.cost {
			continue
		}
		dominated := false
		for m, t := range targets {
			if m&item.mask == m && t.cost <= item.cost {
				dominated = true
				break
			}
		}
		if dominated {
			continue
		}
		if extended.hasGoal(item.state, goal) {
			insert(targets, item.mask, item.cost, row.path)
			continue
		}
		for _, a := range g.Forward[item.state] {
			owner := extended.Edges[a.Index].Owner
			newMask := item.mask | bitsOf[owner]
			newPath := append(append([]int{}, row.path...), a.Index)
			if insert(labels[a.To], newMask, item.cost+a.Cost, newPath) {
				heap.Push(queue, permItem{cost: item.cost + a.Cost, state: a.To, mask: newMask})
			}
		}
	}
	type pair struct {
		mask  uint64
		label permLabel
	}
	pairs := make([]pair, 0, len(targets))
	for m, l := range targets {
		pairs = append(pairs, pair{mask: m, label: l})
	}
	sort.Slice(pairs, func(i, j int) bool {
		if pairs[i].label.cost != pairs[j].label.cost {
			return pairs[i].label.cost < pairs[j].label.cost
		}
		return pairs[i].mask < pairs[j].mask
	})
	out := make([]PermOption, 0, len(pairs))
	for _, p := range pairs {
		edges := make([]int, len(p.label.path))
		copy(edges, p.label.path)
		out = append(out, PermOption{
			AdditionalOwners: additionalNames(names, bitsOf, p.mask),
			Cost:             p.label.cost,
			Edges:            edges,
		})
	}
	return out, nil
}

func extraOwnerNames(candidates []string, m *Model) []string {
	seen := map[string]bool{}
	for _, c := range candidates {
		if !m.AllowedSet[c] && !seen[c] {
			seen[c] = true
		}
	}
	names := make([]string, 0, len(seen))
	for n := range seen {
		names = append(names, n)
	}
	sort.Strings(names)
	return names
}

func withOwners(m *Model, extra []string) *Model {
	owners := make([]string, 0, len(m.AllowedOwners)+len(extra))
	owners = append(owners, m.AllowedOwners...)
	owners = append(owners, extra...)
	set := make(map[string]bool, len(owners))
	for _, o := range owners {
		set[o] = true
	}
	cp := *m
	cp.AllowedOwners = owners
	cp.AllowedSet = set
	return &cp
}

// popMaskCount exposes the lifted-state budget count for Best.
func popMaskCount(mask uint64) int { return bits.OnesCount64(mask) }
