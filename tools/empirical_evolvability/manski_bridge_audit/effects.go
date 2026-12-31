package main

import "math"

type repoVal struct {
	Repo string
	Val  float64
}

type looEntry struct {
	DroppedRepo string  `json:"dropped_repo"`
	Dropped     int     `json:"dropped_interventions"`
	Remaining   int     `json:"remaining_interventions"`
	Mean        float64 `json:"mean"`
	Sign        int     `json:"sign"`
}

// LOOResult is a leave-one-repo-out stability report for a pooled mean.
type LOOResult struct {
	Metric     string     `json:"metric"`
	Full       float64    `json:"full_mean"`
	FullSign   int        `json:"full_sign"`
	Entries    []looEntry `json:"entries"`
	SignStable bool       `json:"sign_stable"`
	MinMean    float64    `json:"min_loo_mean"`
	MaxMean    float64    `json:"max_loo_mean"`
}

func sign(x float64) int {
	if x > 0 {
		return 1
	}
	if x < 0 {
		return -1
	}
	return 0
}

func meanOf(vals []repoVal) float64 {
	if len(vals) == 0 {
		return math.NaN()
	}
	var s float64
	for _, v := range vals {
		s += v.Val
	}
	return s / float64(len(vals))
}

// LeaveOneRepoOut drops all cohorts of one repo at a time and reports whether
// every remaining mean keeps the sign of the full mean (zero is unstable).
func LeaveOneRepoOut(metric string, vals []repoVal) LOOResult {
	full := meanOf(vals)
	res := LOOResult{Metric: metric, Full: full, FullSign: sign(full), SignStable: true,
		MinMean: math.Inf(1), MaxMean: math.Inf(-1)}
	var repos []string
	for _, v := range vals {
		seen := false
		for _, r := range repos {
			if r == v.Repo {
				seen = true
				break
			}
		}
		if !seen {
			repos = append(repos, v.Repo)
		}
	}
	for _, repo := range repos {
		var keep []repoVal
		dropped := 0
		for _, v := range vals {
			if v.Repo == repo {
				dropped++
				continue
			}
			keep = append(keep, v)
		}
		m := meanOf(keep)
		e := looEntry{DroppedRepo: repo, Dropped: dropped, Remaining: len(keep), Mean: m, Sign: sign(m)}
		res.Entries = append(res.Entries, e)
		if e.Sign == 0 || e.Sign != res.FullSign {
			res.SignStable = false
		}
		res.MinMean = math.Min(res.MinMean, m)
		res.MaxMean = math.Max(res.MaxMean, m)
	}
	return res
}
