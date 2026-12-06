// Actual Go standard-library sort; synthetic records, no wall-clock inference.
// Run: go run sort_contract.go
package main

import (
	"encoding/json"
	"fmt"
	"math/rand"
	"os"
	"runtime"
	"sort"
)

type rec struct {
	Key int
	ID  int
}
type counted struct {
	a           []rec
	decorated   bool
	less, swaps int
}

func (c *counted) Len() int { return len(c.a) }
func (c *counted) Less(i, j int) bool {
	c.less++
	x, y := c.a[i], c.a[j]
	if x.Key != y.Key {
		return x.Key < y.Key
	}
	return c.decorated && x.ID < y.ID
}
func (c *counted) Swap(i, j int) { c.swaps++; c.a[i], c.a[j] = c.a[j], c.a[i] }
func clone(a []rec) []rec        { return append([]rec(nil), a...) }
func eq(a, b []rec) bool {
	if len(a) != len(b) {
		return false
	}
	for i := range a {
		if a[i] != b[i] {
			return false
		}
	}
	return true
}
func weak(a, orig []rec, desc bool) bool {
	if len(a) != len(orig) {
		return false
	}
	seen := make([]bool, len(a))
	for i, r := range a {
		if r.ID < 0 || r.ID >= len(a) || seen[r.ID] || orig[r.ID] != r {
			return false
		}
		seen[r.ID] = true
		if i > 0 && ((!desc && a[i-1].Key > r.Key) || (desc && a[i-1].Key < r.Key)) {
			return false
		}
	}
	return true
}
func stable(a, orig []rec, desc bool) bool {
	if !weak(a, orig, desc) {
		return false
	}
	for i := 1; i < len(a); i++ {
		if a[i-1].Key == a[i].Key && a[i-1].ID > a[i].ID {
			return false
		}
	}
	return true
}
func check(ok bool, msg string) {
	if !ok {
		panic(msg)
	}
}

type summary struct {
	N, Keys, Cases, UnstableFailures, ReverseFailures                int
	StableLess, StableSwap, DecorLess, DecorSwap, SortLess, SortSwap int
	StableMoreSwaps, DecorMoreSwaps, StableMoreLess, DecorMoreLess   int
}
type witness struct{ Input, Weak, Stable []rec }

func main() {
	rng := rand.New(rand.NewSource(3407))
	rows := []summary{}
	var first *witness
	for _, n := range []int{8, 16, 64, 256} {
		for _, keys := range []int{2, 4, 16} {
			s := summary{N: n, Keys: keys}
			for trial := 0; trial < 128; trial++ {
				orig := make([]rec, n)
				for i := range orig {
					orig[i] = rec{rng.Intn(keys), i}
				}
				a, b, c := &counted{a: clone(orig)}, &counted{a: clone(orig)}, &counted{a: clone(orig), decorated: true}
				sort.Sort(a)
				sort.Stable(b)
				sort.Sort(c)
				check(weak(a.a, orig, false), "weak contract")
				check(stable(b.a, orig, false), "stable contract")
				check(stable(c.a, orig, false) && eq(b.a, c.a), "lexicographic refinement")
				if !stable(a.a, orig, false) {
					s.UnstableFailures++
					if first == nil {
						first = &witness{orig, a.a, b.a}
					}
				}
				d := &counted{a: clone(orig)}
				sort.Stable(sort.Reverse(d))
				check(stable(d.a, orig, true), "stable reverse comparator")
				reversed := clone(b.a)
				for i, j := 0, len(reversed)-1; i < j; i, j = i+1, j-1 {
					reversed[i], reversed[j] = reversed[j], reversed[i]
				}
				check(weak(reversed, orig, true), "reversed weak")
				seen := map[int]bool{}
				tie := false
				for _, r := range orig {
					if seen[r.Key] {
						tie = true
					}
					seen[r.Key] = true
				}
				check((!eq(d.a, reversed)) == tie, "reversal obstruction")
				if !eq(d.a, reversed) {
					s.ReverseFailures++
				}
				s.Cases++
				s.StableLess += b.less
				s.StableSwap += b.swaps
				s.DecorLess += c.less
				s.DecorSwap += c.swaps
				s.SortLess += a.less
				s.SortSwap += a.swaps
				if b.swaps > c.swaps {
					s.StableMoreSwaps++
				} else if c.swaps > b.swaps {
					s.DecorMoreSwaps++
				}
				if b.less > c.less {
					s.StableMoreLess++
				} else if c.less > b.less {
					s.DecorMoreLess++
				}
			}
			rows = append(rows, s)
		}
	}
	check(first != nil, "missing unstable witness")
	out := struct {
		Version      string
		Seed         int
		Rows         []summary
		FirstWitness *witness
	}{runtime.Version(), 3407, rows, first}
	enc := json.NewEncoder(os.Stdout)
	enc.SetIndent("", "  ")
	if err := enc.Encode(out); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
