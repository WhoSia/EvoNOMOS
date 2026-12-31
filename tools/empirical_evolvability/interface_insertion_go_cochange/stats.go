package main

import (
	"math/rand"
	"sort"
)

func mean(xs []float64) float64 {
	sum := 0.0
	for _, x := range xs {
		sum += x
	}
	return sum / float64(len(xs))
}

// rates returns the mean per-event client co-modification rate, the mean
// control rate and the event count for one event class.
func rates(ev []Event, k int, class string) (q, ctrl *float64, n int) {
	var qs, cs []float64
	for _, e := range ev {
		if e.Class != class {
			continue
		}
		qs = append(qs, float64(e.Cost)/float64(k))
		if e.CtrlRate != nil {
			cs = append(cs, *e.CtrlRate)
		}
	}
	n = len(qs)
	if n > 0 {
		v := mean(qs)
		q = &v
	}
	if len(cs) > 0 {
		v := mean(cs)
		ctrl = &v
	}
	return q, ctrl, n
}

func bootCI(vals []float64, s int64) []*float64 {
	if len(vals) == 0 {
		return []*float64{nil, nil}
	}
	rng := rand.New(rand.NewSource(s))
	bs := make([]float64, bootN)
	for b := range bs {
		sum := 0.0
		for range vals {
			sum += vals[rng.Intn(len(vals))]
		}
		bs[b] = sum / float64(len(vals))
	}
	sort.Float64s(bs)
	lo, hi := bs[int(0.025*bootN)], bs[int(0.975*bootN)-1]
	return []*float64{&lo, &hi}
}

func stat(iv *Intervention, key string) *float64 {
	v, _ := iv.Stats[key].(*float64)
	return v
}
