package main

import "fmt"

// finalize applies the pre-registered decision rule and writes the fixed notes.
func finalize(rep *AuditReport) {
	rep.Checks = BuildChecks(rep)
	rep.Verdict = "BRIDGE_PASS"
	for _, c := range rep.Checks {
		if !c.Pass {
			rep.Verdict = "BRIDGE_GAP"
		}
	}
	rep.Notes = []string{
		"Read-only audit of frozen, already-committed results; no new data, no git-history re-scan, no confirmatory run.",
		"Field verdicts stay INSUFFICIENT_COHORT and no claim gate changes (C2 HYPOTHESIS, C5 BLOCKED, LAW-R2 HOLD).",
		"Manski bounds assume nothing about exchangeability across the before/after windows; a width-1 identified set states what the sparse cohort alone identifies, not evidence for or against C2.",
		fmt.Sprintf("Constructed sign agreement is exploratory: %d agree, %d disagree, %d tie.", rep.Sign.Agree, rep.Sign.Disagree, rep.Sign.Tie),
	}
}
