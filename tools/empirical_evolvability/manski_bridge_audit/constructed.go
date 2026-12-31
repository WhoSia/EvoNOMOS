package main

import (
	"encoding/json"
	"math"
	"os"
	"sort"
)

type constructedArm struct {
	Mean     float64 `json:"mean"`
	Lo       float64 `json:"lo"`
	Hi       float64 `json:"hi"`
	Credited bool    `json:"credited"`
}

type constructedCell struct {
	Comp     string         `json:"comp"`
	K        int            `json:"k"`
	M        int            `json:"m"`
	R        float64        `json:"r"`
	Analytic float64        `json:"analytic"`
	Edit     constructedArm `json:"edit"`
}

type constructedScan struct {
	Classification string            `json:"classification"`
	Status         string            `json:"status"`
	ProtocolCommit string            `json:"protocol_commit"`
	Cells          []constructedCell `json:"cells"`
}

func loadConstructed(path string) (constructedScan, error) {
	var s constructedScan
	b, err := os.ReadFile(path)
	if err != nil {
		return s, err
	}
	err = json.Unmarshal(b, &s)
	return s, err
}

// DipCells returns the dip-concrete arm cells (88): the constructed grid.
func DipCells(cells []constructedCell) []constructedCell {
	var out []constructedCell
	for _, c := range cells {
		if c.Comp == "dip-concrete" {
			out = append(out, c)
		}
	}
	return out
}

// GridK returns the sorted distinct k values of the constructed grid.
func GridK(cells []constructedCell) []int {
	ks := make([]int, 0, len(cells))
	for _, c := range cells {
		ks = append(ks, c.K)
	}
	sort.Ints(ks)
	out := ks[:0]
	for i, x := range ks {
		if i == 0 || x != ks[i-1] {
			out = append(out, x)
		}
	}
	return out
}

// AnalyticDev is max |analytic - (1 - r(k+1))| over the dip-concrete cells,
// the constructed analytic dip-minus-concrete edit difference.
func AnalyticDev(dip []constructedCell) float64 {
	dev := 0.0
	for _, c := range dip {
		dev = math.Max(dev, math.Abs(c.Analytic-(1-c.R*(float64(c.K)+1))))
	}
	return dev
}
