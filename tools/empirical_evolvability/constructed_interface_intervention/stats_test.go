package main

import (
	"math/rand"
	"testing"
)

func TestBootCIConstantZero(t *testing.T) {
	reps := make([]float64, replicates)
	c := bootCI(reps, rand.New(rand.NewSource(1)))
	if c.Mean != 0 || c.Lo != 0 || c.Hi != 0 || c.Credited {
		t.Fatalf("zero slice gave %+v", c)
	}
}

func TestBootCINegative(t *testing.T) {
	reps := make([]float64, replicates)
	for i := range reps {
		reps[i] = -1
	}
	c := bootCI(reps, rand.New(rand.NewSource(1)))
	if c.Mean != -1 || c.Lo != -1 || c.Hi != -1 || !c.Credited {
		t.Fatalf("negative slice gave %+v", c)
	}
}

func TestBootCIMixed(t *testing.T) {
	reps := make([]float64, replicates)
	for i := range reps {
		if i%2 == 0 {
			reps[i] = 1
		} else {
			reps[i] = -1
		}
	}
	c := bootCI(reps, rand.New(rand.NewSource(7)))
	if c.Credited {
		t.Fatalf("symmetric mixed slice must not be credited: %+v", c)
	}
	if !(c.Lo < 0 && c.Hi > 0) {
		t.Fatalf("CI should straddle zero: %+v", c)
	}
}

func TestBootCIDeterministic(t *testing.T) {
	reps := make([]float64, replicates)
	for i := range reps {
		reps[i] = float64(i%5) - 2
	}
	a := bootCI(reps, rand.New(rand.NewSource(20261231)))
	b := bootCI(reps, rand.New(rand.NewSource(20261231)))
	if a != b {
		t.Fatalf("not deterministic: %+v vs %+v", a, b)
	}
}
