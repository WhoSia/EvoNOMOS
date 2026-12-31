package main

import (
	"fmt"
	"hash/fnv"
	"math/rand"
)

const (
	replicates = 40
	eventsPer  = 100
	bootstrap  = 2000
	bootSeed   = int64(20261231)
)

var (
	kGrid = []int{1, 2, 4, 8}
	mGrid = []int{1, 3}
	rGrid = []float64{0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0}
)

func fnvSeed(s string) int64 {
	h := fnv.New64a()
	h.Write([]byte(s))
	return int64(h.Sum64() & 0x7fffffffffffffff)
}

func replicateSeed(k, m int, r float64, rep int) int64 {
	return fnvSeed(fmt.Sprintf("%d|%d|%.1f|%d", k, m, r, rep))
}

func genEvents(seed int64, m int, r float64) []event {
	rng := rand.New(rand.NewSource(seed))
	evs := make([]event, eventsPer)
	for e := range evs {
		if rng.Float64() < r {
			evs[e] = event{kind: kindSpecific, prov: rng.Intn(m)}
		} else {
			evs[e] = event{kind: kindContract, prov: -1}
		}
	}
	return evs
}
