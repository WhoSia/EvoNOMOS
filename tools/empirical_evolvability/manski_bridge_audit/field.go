package main

import (
	"encoding/json"
	"os"
)

type fieldEvent struct {
	Class string `json:"class"`
	Cost  int    `json:"cost"`
}

type fieldStats struct {
	K               int      `json:"k"`
	NBeforeSpecific int      `json:"n_before_specific"`
	NAfterSpecific  int      `json:"n_after_specific"`
	NBeforeContract int      `json:"n_before_contract"`
	NAfterContract  int      `json:"n_after_contract"`
	QBeforeSpecific *float64 `json:"q_before_specific"`
	QAfterSpecific  *float64 `json:"q_after_specific"`
}

type fieldIntervention struct {
	Repo       string       `json:"repo"`
	Commit     string       `json:"commit"`
	Provider   string       `json:"provider"`
	Interfaces []string     `json:"interfaces"`
	Clients    []string     `json:"clients"`
	Before     []fieldEvent `json:"before"`
	After      []fieldEvent `json:"after"`
	Stats      fieldStats   `json:"stats"`
}

type fieldSummary struct {
	InterventionsFound int    `json:"interventions_found"`
	Eligible           int    `json:"eligible"`
	VerdictH1          string `json:"verdict_H1"`
	VerdictH2          string `json:"verdict_H2"`
}

type fieldScan struct {
	Summary       fieldSummary        `json:"summary"`
	Interventions []fieldIntervention `json:"interventions"`
}

func loadFieldScan(path string) (fieldScan, error) {
	var s fieldScan
	b, err := os.ReadFile(path)
	if err != nil {
		return s, err
	}
	err = json.Unmarshal(b, &s)
	return s, err
}
