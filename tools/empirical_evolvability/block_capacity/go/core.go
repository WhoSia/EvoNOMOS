// Go port of ../../block_capacity.py (C5 block codes and colorings; Lovasz 1979
// theta certificate). Its JSON output is byte-identical to the Python output.
package main

import "math"

type blockRow struct {
	Block                       int `json:"block"`
	Vertices                    int `json:"vertices"`
	Colors                      int `json:"colors"`
	IndependentWitness          int `json:"independent_witness"`
	WithinColorPairs            int `json:"within_color_pairs"`
	IndependentCoordinateColors int `json:"independent_coordinate_colors"`
}

func thetaCertificate() bool {
	t := math.Cos(math.Pi / 5)
	x := 5 * t / (1 + t)
	return math.Abs(x-math.Sqrt(5)) <= 1e-9*math.Max(math.Abs(x), math.Sqrt(5))
}

// decodeWord maps idx to its n base-5 digits (itertools.product order).
func decodeWord(idx, n int) []int {
	w := make([]int, n)
	for i := n - 1; i >= 0; i-- {
		w[i] = idx % 5
		idx /= 5
	}
	return w
}

func adjacent(a, b []int) bool {
	diff := false
	for i := range a {
		d := ((a[i]-b[i])%5 + 5) % 5
		diff = diff || d != 0
		if d != 0 && d != 1 && d != 4 {
			return false
		}
	}
	return diff
}

func colorCode(w []int) int {
	code := 0
	for i := 0; i < len(w); i += 2 {
		code = code*5 + ((w[i]-2*w[i+1])%5+5)%5
	}
	return code
}
