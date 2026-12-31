package main

import (
	"crypto/sha256"
	"encoding/hex"
	"os"
)

const (
	auditClass = "READ_ONLY_AUDIT — Manski partial identification on frozen field scans and constructed-grid bridge checks; exploratory; no new data; no claim-gate change (C2 HYPOTHESIS, C5 BLOCKED, LAW-R2 HOLD)"
	auditAlpha = 0.05
)

// Repo-relative input labels recorded in result.json.
const (
	labelPy  = "tools/empirical_evolvability/interface_insertion_cochange/result.json"
	labelGo  = "tools/empirical_evolvability/interface_insertion_go_cochange/result.json"
	labelCon = "tools/empirical_evolvability/constructed_interface_intervention/result.json"
)

// Paths are the three frozen inputs of the read-only audit.
type Paths struct {
	FieldPy     string
	FieldGo     string
	Constructed string
}

func sha256File(path string) (string, error) {
	b, err := os.ReadFile(path)
	if err != nil {
		return "", err
	}
	h := sha256.Sum256(b)
	return hex.EncodeToString(h[:]), nil
}
