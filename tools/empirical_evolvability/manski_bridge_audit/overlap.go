package main

import (
	"math"
	"strconv"
)

// SMDResult is the standardized mean difference between the constructed grid
// and the field cohort for one covariate.
type SMDResult struct {
	Covariate       string  `json:"covariate"`
	MeanConstructed float64 `json:"mean_constructed"`
	MeanField       float64 `json:"mean_field"`
	SDConstructed   float64 `json:"sd_constructed"`
	SDField         float64 `json:"sd_field"`
	SMD             float64 `json:"smd"`
	AbsSMD          float64 `json:"abs_smd"`
	Balanced        bool    `json:"balanced"`
}

func meanSD(xs []float64) (float64, float64) {
	var s float64
	for _, x := range xs {
		s += x
	}
	m := s / float64(len(xs))
	var v float64
	for _, x := range xs {
		d := x - m
		v += d * d
	}
	return m, math.Sqrt(v / float64(len(xs)))
}

// StandardizedMeanDifference = (mean_C - mean_F) / sqrt((sd_C^2 + sd_F^2)/2)
// with population standard deviations (divisor n); balanced iff |SMD| <= 0.25.
// Two identical constant groups give SMD = 0; a zero pooled SD with unequal
// means gives an infinite SMD.
func StandardizedMeanDifference(cov string, constructed, field []float64) SMDResult {
	mc, sc := meanSD(constructed)
	mf, sf := meanSD(field)
	den := math.Sqrt((sc*sc + sf*sf) / 2)
	smd := 0.0
	switch {
	case den == 0 && mc == mf:
	case den == 0:
		smd = math.Copysign(math.Inf(1), mc-mf)
	default:
		smd = (mc - mf) / den
	}
	return SMDResult{Covariate: cov, MeanConstructed: mc, MeanField: mf,
		SDConstructed: sc, SDField: sf, SMD: smd, AbsSMD: math.Abs(smd), Balanced: math.Abs(smd) <= 0.25}
}

// SupportResult records how many field cohorts lie in the constructed support.
type SupportResult struct {
	Covariate   string   `json:"covariate"`
	Constructed []string `json:"constructed_support"`
	FieldValues []string `json:"field_values"`
	InSupport   int      `json:"field_in_support"`
	Total       int      `json:"field_total"`
	Frac        float64  `json:"frac_in_support"`
	AllIn       bool     `json:"all_in_support"`
}

// SupportK checks exact membership of field k values in the constructed grid k.
func SupportK(grid []int, fieldK []int) SupportResult {
	set := map[int]bool{}
	res := SupportResult{Covariate: "k", Total: len(fieldK)}
	for _, k := range grid {
		set[k] = true
		res.Constructed = append(res.Constructed, strconv.Itoa(k))
	}
	for _, k := range fieldK {
		res.FieldValues = append(res.FieldValues, strconv.Itoa(k))
		if set[k] {
			res.InSupport++
		}
	}
	res.Frac = float64(res.InSupport) / float64(res.Total)
	res.AllIn = res.InSupport == res.Total
	return res
}

// SupportR checks that each field r-hat lies inside the constructed r grid hull.
func SupportR(lo, hi float64, fieldR []float64) SupportResult {
	res := SupportResult{Covariate: "r_hat", Total: len(fieldR),
		Constructed: []string{strconv.FormatFloat(lo, 'g', -1, 64) + ".." + strconv.FormatFloat(hi, 'g', -1, 64)}}
	for _, r := range fieldR {
		res.FieldValues = append(res.FieldValues, strconv.FormatFloat(r, 'f', 4, 64))
		if r >= lo && r <= hi {
			res.InSupport++
		}
	}
	res.Frac = float64(res.InSupport) / float64(res.Total)
	res.AllIn = res.InSupport == res.Total
	return res
}
