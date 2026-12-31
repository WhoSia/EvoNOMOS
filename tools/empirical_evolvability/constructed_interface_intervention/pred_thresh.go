package main

import (
	"fmt"
	"math"
	"strconv"
)

func firstWithin(sum compSummary, thr func(k int) float64) bool {
	for _, k := range kGrid {
		t := thr(k)
		for _, m := range mGrid {
			key := fmt.Sprintf("%d,%d", k, m)
			rk, ok := sum.FirstMeanNeg[key]
			if !ok {
				return false
			}
			rv, _ := strconv.ParseFloat(rk, 64)
			if math.Abs(rv-t) > 0.1+1e-9 {
				return false
			}
		}
	}
	return true
}

func thresholdsHold(sum compSummary) bool {
	return firstWithin(sum, func(k int) float64 { return 1.0 / float64(k+1) })
}

func overThresholdsHold(sum compSummary) bool {
	return firstWithin(sum, func(k int) float64 { return float64(k+1) / float64(2*k+1) })
}

func closureAndFootprint() (map[string]map[string]closureResult, map[string]map[string]int, bool) {
	closure := map[string]map[string]closureResult{}
	foot := map[string]map[string]int{}
	ok := true
	for _, k := range kGrid {
		for _, m := range mGrid {
			key := fmt.Sprintf("%d,%d", k, m)
			for _, a := range arms {
				if closure[a] == nil {
					closure[a] = map[string]closureResult{}
					foot[a] = map[string]int{}
				}
				cr := measureClosure(render(a, k, m, initialState(m)), k, m)
				closure[a][key] = cr
				el, eg := expectedClosure(a, k, m)
				if cr.Local != el || cr.Global != eg {
					ok = false
				}
				foot[a][key] = footprint(a, k, m)["changed"]
			}
		}
	}
	return closure, foot, ok
}
