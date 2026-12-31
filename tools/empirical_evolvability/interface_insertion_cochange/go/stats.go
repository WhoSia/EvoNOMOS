package main

import (
	"math"
	"sort"
)

const (
	minSpec   = 3
	minCohort = 5
	seedBase  = 20261231
	bootReps  = 2000
)

// pySum replicates CPython 3.12+ sum() on floats (Neumaier compensated summation).
func pySum(vals []float64) float64 {
	s, c := 0.0, 0.0
	for _, x := range vals {
		t := s + x
		if math.Abs(s) >= math.Abs(x) {
			c += (s - t) + x
		} else {
			c += (x - t) + s
		}
		s = t
	}
	return s + c
}

func meanFloats(vals []float64) float64 {
	return pySum(vals) / float64(len(vals))
}

func meanPtr(vals []float64) *float64 {
	if len(vals) == 0 {
		return nil
	}
	v := meanFloats(vals)
	return &v
}

// rates returns mean cost/k, mean control rate and event count for one class.
func rates(ev []Event, k int, cls string) (*float64, *float64, int) {
	var costs []float64
	var ctrls []float64
	for _, e := range ev {
		if e.Class != cls {
			continue
		}
		costs = append(costs, float64(e.Cost)/float64(k))
		if e.CtrlRate != nil {
			ctrls = append(ctrls, *e.CtrlRate)
		}
	}
	if len(costs) == 0 {
		return nil, nil, 0
	}
	q := meanFloats(costs)
	return &q, meanPtr(ctrls), len(costs)
}

// bootCI is the intervention-cluster percentile bootstrap interval.
func bootCI(vals []float64, seed int64) [2]*float64 {
	if len(vals) == 0 {
		return [2]*float64{nil, nil}
	}
	rng := newPyRand(seed)
	bs := make([]float64, bootReps)
	for i := 0; i < bootReps; i++ {
		draw := make([]float64, len(vals))
		for j := range vals {
			draw[j] = vals[rng.randbelow(len(vals))]
		}
		bs[i] = pySum(draw) / float64(len(vals))
	}
	sort.Float64s(bs)
	lo := bs[int(0.025*float64(bootReps))]
	hi := bs[int(0.975*float64(bootReps))-1]
	return [2]*float64{&lo, &hi}
}

func verdictH1(ci [2]*float64) string {
	if *ci[1] < 0 {
		return "PASS"
	}
	if *ci[0] >= 0 {
		return "FALSIFIED"
	}
	return "INCONCLUSIVE"
}

func verdictH2(Dc float64, cc [2]*float64) string {
	if Dc >= 0 && *cc[1] > 0 {
		return "PASS"
	}
	if *cc[1] < 0 {
		return "FALSIFIED"
	}
	return "INCONCLUSIVE"
}
