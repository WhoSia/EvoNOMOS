package main

import (
	"encoding/json"
	"testing"
)

// Captured from `python3 ../../block_capacity.py` (Python 3.12.16), sha256
// f9f58989d2755b835f95c8769c4fb58cd75f016c002d10a9d2ada894d72dad9e.
const pythonGolden = "[\n  {\n    \"block\": 2,\n    \"vertices\": 25,\n    \"colors\": 5,\n    \"independent_witness\": 5,\n    \"within_color_pairs\": 50,\n    \"independent_coordinate_colors\": 9\n  },\n  {\n    \"block\": 4,\n    \"vertices\": 625,\n    \"colors\": 25,\n    \"independent_witness\": 25,\n    \"within_color_pairs\": 7500,\n    \"independent_coordinate_colors\": 81\n  }\n]\n"

func TestOutputMatchesPythonGolden(t *testing.T) {
	b, err := json.MarshalIndent(runBlocks(), "", "  ")
	if err != nil {
		t.Fatal(err)
	}
	if string(b)+"\n" != pythonGolden {
		t.Fatalf("Go output differs from the Python golden:\n%s", b)
	}
}

func TestAdjacentAndColorCode(t *testing.T) {
	cases := []struct {
		a, b []int
		want bool
	}{
		{[]int{0, 0}, []int{0, 0}, false},
		{[]int{0, 0}, []int{1, 0}, true},
		{[]int{0, 0}, []int{4, 4}, true},
		{[]int{0, 0}, []int{2, 0}, false},
		{[]int{0, 1}, []int{1, 3}, false},
	}
	for _, c := range cases {
		if adjacent(c.a, c.b) != c.want {
			t.Fatalf("adjacent(%v,%v) != %v", c.a, c.b, c.want)
		}
	}
	if colorCode([]int{0, 0}) != 0 || colorCode([]int{1, 0}) != 1 || colorCode([]int{0, 3}) != 4 || !thetaCertificate() {
		t.Fatal("color code or theta certificate wrong")
	}
}
