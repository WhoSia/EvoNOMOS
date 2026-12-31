package main

import "math"

// Validation cross-checks the recomputed counts and rates against the published
// summaries and stats of the two frozen field scans.
type Validation struct {
	Found              map[string]int `json:"found_recomputed"`
	EligibleRecomputed map[string]int `json:"eligible_recomputed"`
	EligiblePublished  map[string]int `json:"eligible_published"`
	FoundPublished     map[string]int `json:"found_published"`
	EligibleMatch      bool           `json:"eligible_match"`
	FoundMatch         bool           `json:"found_match"`
	StatsCountMismatch int            `json:"stats_count_mismatch"`
	QMaxAbsDiff        float64        `json:"q_max_abs_diff_vs_published"`
	KMismatch          int            `json:"k_vs_len_clients_mismatch"`
	AllOK              bool           `json:"all_ok"`
}

func checkScan(lang string, scan fieldScan, rows []FieldRow, v *Validation) {
	v.Found[lang] = len(rows)
	v.EligibleRecomputed[lang] = len(eligibleRows(rows))
	v.EligiblePublished[lang] = scan.Summary.Eligible
	v.FoundPublished[lang] = scan.Summary.InterventionsFound
	for i, it := range scan.Interventions {
		r := rows[i]
		if r.NSpecBefore != it.Stats.NBeforeSpecific || r.NSpecAfter != it.Stats.NAfterSpecific ||
			r.NConBefore != it.Stats.NBeforeContract || r.NConAfter != it.Stats.NAfterContract {
			v.StatsCountMismatch++
		}
		if it.Stats.QBeforeSpecific != nil && r.NSpecBefore > 0 {
			v.QMaxAbsDiff = math.Max(v.QMaxAbsDiff, math.Abs(r.QBefore-*it.Stats.QBeforeSpecific))
		}
		if it.Stats.QAfterSpecific != nil && r.NSpecAfter > 0 {
			v.QMaxAbsDiff = math.Max(v.QMaxAbsDiff, math.Abs(r.QAfter-*it.Stats.QAfterSpecific))
		}
		if r.K != len(it.Clients) {
			v.KMismatch++
		}
	}
}

// ValidateScans returns the cross-check block for the Python and Go field scans.
func ValidateScans(py, goScan fieldScan, pyRows, goRows []FieldRow) Validation {
	v := Validation{
		Found:              map[string]int{},
		EligibleRecomputed: map[string]int{},
		EligiblePublished:  map[string]int{},
		FoundPublished:     map[string]int{},
	}
	checkScan("python", py, pyRows, &v)
	checkScan("go", goScan, goRows, &v)
	v.EligibleMatch = v.EligibleRecomputed["python"] == v.EligiblePublished["python"] &&
		v.EligibleRecomputed["go"] == v.EligiblePublished["go"]
	v.FoundMatch = v.Found["python"] == v.FoundPublished["python"] &&
		v.Found["go"] == v.FoundPublished["go"]
	v.AllOK = v.EligibleMatch && v.FoundMatch && v.StatsCountMismatch == 0 &&
		v.KMismatch == 0 && v.QMaxAbsDiff < 1e-12
	return v
}
