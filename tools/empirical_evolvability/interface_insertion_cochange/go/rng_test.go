package main

import (
	"math"
	"reflect"
	"testing"
)

func draws(r *pyRand, n, count int) []int {
	out := make([]int, count)
	for i := range out {
		out[i] = r.randbelow(n)
	}
	return out
}

// TestPyRandGolden pins CPython random.Random(seed).randrange sequences.
func TestPyRandGolden(t *testing.T) {
	cases := []struct {
		seed, n int
		count   int
		want    []int
	}{
		{20261231, 6, 20, []int{2, 2, 5, 5, 0, 3, 2, 5, 0, 4, 2, 1, 1, 0, 0, 2, 2, 4, 4, 4}},
		{20261232, 6, 12, []int{4, 5, 3, 3, 4, 5, 3, 5, 3, 3, 0, 3}},
		{20261231, 3, 12, []int{1, 1, 2, 2, 0, 1, 1, 2, 0, 2, 1, 0}},
	}
	for _, c := range cases {
		got := draws(newPyRand(int64(c.seed)), c.n, c.count)
		if !reflect.DeepEqual(got, c.want) {
			t.Fatalf("seed %d n=%d: got %v want %v", c.seed, c.n, got, c.want)
		}
	}
	r := newPyRand(20261231)
	draws(r, 3, 12)
	if !reflect.DeepEqual(draws(r, 1, 5), []int{0, 0, 0, 0, 0}) {
		t.Fatal("randbelow(1) must be all zero")
	}
	if got := draws(r, 7, 12); !reflect.DeepEqual(got, []int{4, 4, 4, 1, 6, 2, 4, 0, 4, 1, 6, 6}) {
		t.Fatalf("n=7 continuation: %v", got)
	}
}

func TestPySumNeumaier(t *testing.T) {
	if got := pySum([]float64{0.1, 0.1, 0.1}); got != 0.30000000000000004 {
		t.Fatalf("sum 0.1*3 = %v", got)
	}
	if got := pySum([]float64{1e100, 1.0, -1e100, 1.0}); got != 2.0 {
		t.Fatalf("compensated sum = %v", got)
	}
	if got := meanFloats([]float64{0.1, 0.1, 0.1}); got != 0.10000000000000002 {
		t.Fatalf("mean = %v", got)
	}
}

// TestBootCIGolden pins boot_ci on a sample sequence from Python.
func TestBootCIGolden(t *testing.T) {
	vals := []float64{0.1, 0.2, -0.3, 0.05, 0.4, -0.1}
	ci := bootCI(vals, 20261231)
	if math.Abs(*ci[0]-(-0.11666666666666665)) > 1e-15 || math.Abs(*ci[1]-0.23333333333333336) > 1e-15 {
		t.Fatalf("bootCI = [%v, %v]", *ci[0], *ci[1])
	}
	ci = bootCI(nil, 1)
	if ci[0] != nil || ci[1] != nil {
		t.Fatal("empty bootCI must be [null, null]")
	}
}
