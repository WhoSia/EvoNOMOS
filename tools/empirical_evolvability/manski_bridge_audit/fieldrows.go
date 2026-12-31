package main

import "math"

// MinSpecificPerWindow is the sealed field eligibility rule (Q239 protocol):
// at least 3 specific events in both the before and the after 40-commit window.
const MinSpecificPerWindow = 3

// FieldRow is one field intervention with counts recomputed from its events.
type FieldRow struct {
	Lang          string
	Repo          string
	Commit        string
	Provider      string
	K             int
	Eligible      bool
	NSpecBefore   int
	NSpecAfter    int
	NConBefore    int
	NConAfter     int
	CostlyBefore  int
	CostlyAfter   int
	CostSumBefore int
	CostSumAfter  int
	QBefore       float64
	QAfter        float64
	DeltaQ        float64
}

// ID names a cohort by repo and changed provider.
func (r FieldRow) ID() string { return r.Repo + ":" + r.Provider }

// Counts maps Y = 1{cost >= 1} and T = 1{after window} to a 2x2 table.
func (r FieldRow) Counts() Counts {
	return Counts{N: r.NSpecBefore + r.NSpecAfter, N11: r.CostlyAfter, N01: r.CostlyBefore, N1: r.NSpecAfter}
}

// RHat is the field analogue of the constructed demand share r: specific
// events over all events in both windows.
func (r FieldRow) RHat() float64 {
	sp := r.NSpecBefore + r.NSpecAfter
	return float64(sp) / float64(sp+r.NConBefore+r.NConAfter)
}

// BinaryDelta is the plug-in before/after difference in P(costly).
func (r FieldRow) BinaryDelta() float64 {
	return float64(r.CostlyAfter)/float64(r.NSpecAfter) - float64(r.CostlyBefore)/float64(r.NSpecBefore)
}

func countEvents(evs []fieldEvent) (spec, con, costly, costSum int) {
	for _, e := range evs {
		switch e.Class {
		case "specific":
			spec++
			costSum += e.Cost
			if e.Cost >= 1 {
				costly++
			}
		case "contract":
			con++
		}
	}
	return
}

// fieldRows recomputes every count and rate from the event lists; q = mean
// cost per client package = mean(cost/k), the published scan statistic.
func fieldRows(lang string, its []fieldIntervention) []FieldRow {
	rows := make([]FieldRow, 0, len(its))
	for _, it := range its {
		r := FieldRow{Lang: lang, Repo: it.Repo, Commit: it.Commit, Provider: it.Provider, K: it.Stats.K}
		r.NSpecBefore, r.NConBefore, r.CostlyBefore, r.CostSumBefore = countEvents(it.Before)
		r.NSpecAfter, r.NConAfter, r.CostlyAfter, r.CostSumAfter = countEvents(it.After)
		r.Eligible = r.NSpecBefore >= MinSpecificPerWindow && r.NSpecAfter >= MinSpecificPerWindow
		r.QBefore, r.QAfter = math.NaN(), math.NaN()
		if r.NSpecBefore > 0 {
			r.QBefore = float64(r.CostSumBefore) / (float64(r.NSpecBefore) * float64(r.K))
		}
		if r.NSpecAfter > 0 {
			r.QAfter = float64(r.CostSumAfter) / (float64(r.NSpecAfter) * float64(r.K))
		}
		r.DeltaQ = r.QAfter - r.QBefore
		rows = append(rows, r)
	}
	return rows
}

func eligibleRows(rows []FieldRow) []FieldRow {
	out := make([]FieldRow, 0, len(rows))
	for _, r := range rows {
		if r.Eligible {
			out = append(out, r)
		}
	}
	return out
}
