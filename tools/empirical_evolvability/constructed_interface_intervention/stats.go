package main

import (
	"math"
	"math/rand"
	"sort"
)

type ci struct {
	Mean     float64 `json:"mean"`
	Lo       float64 `json:"lo"`
	Hi       float64 `json:"hi"`
	Credited bool    `json:"credited"`
}

func round4(x float64) float64 {
	r := math.Round(x*1e4) / 1e4
	if r == 0 {
		return 0
	}
	return r
}

func mean(xs []float64) float64 {
	if len(xs) == 0 {
		return 0
	}
	s := 0.0
	for _, v := range xs {
		s += v
	}
	return s / float64(len(xs))
}

// bootCI is the paired bootstrap over replicate cluster means: percentile 95% CI, B resamples.
func bootCI(reps []float64, rng *rand.Rand) ci {
	n := len(reps)
	m := mean(reps)
	sample := make([]float64, bootstrap)
	for b := 0; b < bootstrap; b++ {
		s := 0.0
		for i := 0; i < n; i++ {
			s += reps[rng.Intn(n)]
		}
		sample[b] = s / float64(n)
	}
	sort.Float64s(sample)
	lo := sample[int(math.Floor(0.025*float64(bootstrap)))]
	hi := sample[int(math.Floor(0.975*float64(bootstrap)))]
	return ci{Mean: round4(m), Lo: round4(lo), Hi: round4(hi), Credited: hi < 0}
}
