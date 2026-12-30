package main

import (
	"container/heap"
	"fmt"
	"sort"
)

// FrontierRow is the exact repair cost and decreasing witness edge for one state.
type FrontierRow struct {
	Cost     *int `json:"cost"`
	NextEdge *int `json:"next_edge"`
}

type frontierItem struct {
	dist  int
	state string
}

type frontierHeap []frontierItem

func (h frontierHeap) Len() int { return len(h) }
func (h frontierHeap) Less(i, j int) bool {
	if h[i].dist != h[j].dist {
		return h[i].dist < h[j].dist
	}
	return h[i].state < h[j].state
}
func (h frontierHeap) Swap(i, j int) { h[i], h[j] = h[j], h[i] }
func (h *frontierHeap) Push(x any)   { *h = append(*h, x.(frontierItem)) }
func (h *frontierHeap) Pop() any {
	old := *h
	n := len(old)
	item := old[n-1]
	*h = old[:n-1]
	return item
}

func intPtr(v int) *int { return &v }

// Frontier runs one reverse multi-source Dijkstra from every goal state.
// It returns one row for every safe state; unreachable states carry null cost.
func Frontier(g *Graph, goal string) map[string]FrontierRow {
	dist := make(map[string]int)
	nextEdge := make(map[string]int)
	var queue frontierHeap
	for _, s := range g.Safe {
		if g.Model.hasGoal(s, goal) {
			dist[s] = 0
			queue = append(queue, frontierItem{dist: 0, state: s})
		}
	}
	heap.Init(&queue)
	for queue.Len() > 0 {
		item := heap.Pop(&queue).(frontierItem)
		v := item.state
		if d, ok := dist[v]; !ok || d != item.dist {
			continue
		}
		for _, a := range g.Reverse[v] {
			u := a.To
			nd := item.dist + a.Cost
			old, seen := dist[u]
			if !seen || nd < old {
				dist[u] = nd
				nextEdge[u] = a.Index
				heap.Push(&queue, frontierItem{dist: nd, state: u})
			}
		}
	}
	out := make(map[string]FrontierRow, len(g.Safe))
	for _, s := range g.Safe {
		row := FrontierRow{}
		if d, ok := dist[s]; ok {
			row.Cost = intPtr(d)
		}
		if i, ok := nextEdge[s]; ok {
			row.NextEdge = intPtr(i)
		}
		out[s] = row
	}
	return out
}

// Verify checks the distance inequalities and decreasing path witnesses of a frontier.
func Verify(g *Graph, goal string, result map[string]FrontierRow) error {
	if len(result) != len(g.Forward) {
		return fmt.Errorf("certificate state set differs")
	}
	for s := range g.Forward {
		if _, ok := result[s]; !ok {
			return fmt.Errorf("certificate state set differs")
		}
	}
	names := make([]string, 0, len(result))
	for s := range result {
		names = append(names, s)
	}
	sort.Strings(names)
	for _, u := range names {
		row := result[u]
		d, i := row.Cost, row.NextEdge
		target := g.Model.hasGoal(u, goal)
		if d != nil && *d < 0 {
			return fmt.Errorf("invalid distance")
		}
		if target {
			if d == nil || *d != 0 || i != nil {
				return fmt.Errorf("invalid goal certificate")
			}
		} else if d == nil {
			if i != nil {
				return fmt.Errorf("unreachable witness")
			}
		} else {
			if i == nil || *d == 0 {
				return fmt.Errorf("missing decreasing witness")
			}
			ok := false
			for _, a := range g.Forward[u] {
				if a.Index == *i {
					vr, seen := result[a.To]
					if seen && vr.Cost != nil && *d == a.Cost+*vr.Cost {
						ok = true
					}
				}
			}
			if !ok {
				return fmt.Errorf("missing decreasing witness")
			}
		}
		for _, a := range g.Forward[u] {
			vr, seen := result[a.To]
			if !seen || vr.Cost == nil {
				continue
			}
			if d == nil || *d > a.Cost+*vr.Cost {
				return fmt.Errorf("distance inequality failed")
			}
		}
	}
	return nil
}
