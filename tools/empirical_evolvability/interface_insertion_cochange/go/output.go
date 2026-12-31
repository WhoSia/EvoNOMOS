package main

import (
	"bytes"
	"encoding/json"
)

// ordered is a JSON object that keeps Python dict insertion order.
type ordered struct {
	keys []string
	vals map[string]any
}

func newOrdered() *ordered { return &ordered{vals: map[string]any{}} }

func (o *ordered) set(k string, v any) {
	if _, ok := o.vals[k]; !ok {
		o.keys = append(o.keys, k)
	}
	o.vals[k] = v
}

func (o *ordered) MarshalJSON() ([]byte, error) {
	var buf bytes.Buffer
	buf.WriteByte('{')
	for i, k := range o.keys {
		if i > 0 {
			buf.WriteByte(',')
		}
		kb, err := json.Marshal(k)
		if err != nil {
			return nil, err
		}
		vb, err := json.Marshal(o.vals[k])
		if err != nil {
			return nil, err
		}
		buf.Write(kb)
		buf.WriteByte(':')
		buf.Write(vb)
	}
	buf.WriteByte('}')
	return buf.Bytes(), nil
}

// Stats is the per-intervention rate summary dict of run.py.
type Stats struct {
	K                  int      `json:"k"`
	NBeforeSpecific    int      `json:"n_before_specific"`
	NAfterSpecific     int      `json:"n_after_specific"`
	NBeforeContract    int      `json:"n_before_contract"`
	NAfterContract     int      `json:"n_after_contract"`
	QBeforeSpecific    *float64 `json:"q_before_specific"`
	QAfterSpecific     *float64 `json:"q_after_specific"`
	QBeforeContract    *float64 `json:"q_before_contract"`
	QAfterContract     *float64 `json:"q_after_contract"`
	CtrlBeforeSpecific *float64 `json:"ctrl_before_specific"`
	CtrlAfterSpecific  *float64 `json:"ctrl_after_specific"`
}

// RepoEntry is one row of the per-repo summary list.
type RepoEntry struct {
	Repo          string `json:"repo"`
	Head          string `json:"head"`
	Commits       int    `json:"commits"`
	Interventions int    `json:"interventions"`
}

// Output is the top-level result document {"summary", "repos", "interventions"}.
type Output struct {
	Summary       *ordered        `json:"summary"`
	Repos         []RepoEntry     `json:"repos"`
	Interventions []*Intervention `json:"interventions"`
}
