package main

import "math"

// DeltaPoint is one point of the delta-sensitivity corridor.
type DeltaPoint struct {
	Delta      float64 `json:"delta"`
	Lower      float64 `json:"lower"`
	Upper      float64 `json:"upper"`
	CoversZero bool    `json:"covers_zero"`
}

// SensitivityResult is the corridor [theta_S - delta, theta_S + delta] on the
// theta_S scale and its breakdown delta* = |theta_S| (the smallest delta >= 0
// whose corridor contains 0).
type SensitivityResult struct {
	Theta               float64      `json:"theta_s"`
	BreakdownDelta      float64      `json:"breakdown_delta"`
	BreakdownCoversZero bool         `json:"breakdown_covers_zero"`
	Grid                []DeltaPoint `json:"grid"`
}

// SensitivityCorridor evaluates the corridor on a delta grid.
func SensitivityCorridor(theta float64, deltas []float64) SensitivityResult {
	res := SensitivityResult{Theta: theta, BreakdownDelta: math.Abs(theta)}
	for _, d := range deltas {
		p := DeltaPoint{Delta: d, Lower: theta - d, Upper: theta + d}
		p.CoversZero = p.Lower <= 0 && p.Upper >= 0
		res.Grid = append(res.Grid, p)
	}
	bd := res.BreakdownDelta
	res.BreakdownCoversZero = theta-bd <= 0 && theta+bd >= 0
	return res
}
