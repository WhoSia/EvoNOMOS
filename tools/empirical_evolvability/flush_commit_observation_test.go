package middleware

import (
	"encoding/json"
	"fmt"
	"net/http"
	"testing"
)

// Private phase is not observable through the ordinary ResponseWriter contract.
// These are authored logical-state witnesses, not network failures.
type phaseWriter struct {
	*probe
	phase string
}

func (w *phaseWriter) FlushError() error {
	if w.phase == "early_error" {
		w.flushes++
		return errProbe
	}
	return w.probe.flush()
}
func (w *phaseWriter) Flush()               { _ = w.FlushError() }
func (w *phaseWriter) CommittedStatus() int { return w.code }

type passiveTracker struct {
	*tracker
	policy  string
	observe func() int
}

func (w *passiveTracker) FlushError() error {
	e := http.NewResponseController(w.ResponseWriter).Flush()
	switch w.policy {
	case "post_success":
		if e == nil {
			w.code = 200
		}
	case "post_attempt":
		w.code = 200
	case "read_only_status":
		w.code = w.observe()
	}
	return e
}
func (w *passiveTracker) Flush() { _ = w.FlushError() }

type transparent struct{ http.ResponseWriter }

func (w transparent) Unwrap() http.ResponseWriter { return w.ResponseWriter }

type observation struct {
	Arm, Phase, Error                                                                  string
	Status, BaseStatus, HeaderCalls, FinalStatus, FinalHeaderCalls, BodyBytes, Flushes int
	Pass                                                                               bool
}

func TestCommitObservation(t *testing.T) {
	phases := []string{"early_error", "late_error", "success"}
	arms := []string{"precommit", "post_success", "post_attempt", "read_only_status"}
	run := func(arm, phase string, depth int) observation {
		p := &probe{h: make(http.Header), fail: phase == "late_error"}
		b := &phaseWriter{p, phase}
		var raw http.ResponseWriter = b
		for i := 0; i < depth; i++ {
			raw = transparent{raw}
		}
		var w http.ResponseWriter = raw
		var status func() int = func() int { return p.code }
		if arm == "precommit" {
			m := makeWriter("conditional", raw)
			w = m
			status = m.Status
		} else if arm != "direct" {
			m := &passiveTracker{tracker: &tracker{ResponseWriter: raw}, policy: arm}
			if arm == "read_only_status" {
				m.observe = b.CommittedStatus
			}
			w = m
			status = m.Status
		}
		r := observation{Arm: arm, Phase: phase, Error: classify(http.NewResponseController(w).Flush()), Status: status(), BaseStatus: p.code, HeaderCalls: p.headers}
		w.WriteHeader(201)
		n, e := w.Write([]byte("x"))
		if n != 1 || e != nil {
			t.Fatal(n, e)
		}
		r.FinalStatus = p.code
		r.FinalHeaderCalls = p.headers
		r.BodyBytes = p.bytes
		r.Flushes = p.flushes
		return r
	}
	refs := map[string]observation{}
	for _, p := range phases {
		r := run("direct", p, 0)
		r.Pass = true
		refs[p] = r
	}
	// Direct reference explicitly attempts WriteHeader even if already committed.
	// A tracking wrapper should suppress this redundant downstream attempt; compare
	// semantic outcome and immediate state, with exactly one final header call.
	check := func(r, ref observation) bool {
		return r.Error == ref.Error && r.Status == ref.Status && r.BaseStatus == ref.BaseStatus && r.HeaderCalls == ref.HeaderCalls && r.FinalStatus == ref.FinalStatus && r.FinalHeaderCalls == 1 && r.BodyBytes == ref.BodyBytes && r.Flushes == ref.Flushes
	}
	rows := []observation{}
	for _, a := range arms {
		for _, p := range phases {
			r := run(a, p, 0)
			r.Pass = check(r, refs[p])
			want := a == "read_only_status" || p == "success" || (p == "early_error" && a == "post_success") || (p == "late_error" && (a == "precommit" || a == "post_attempt"))
			if r.Pass != want {
				t.Errorf("prediction mismatch: %+v expected %v", r, want)
			}
			rows = append(rows, r)
		}
	}
	depths := []observation{}
	for d := 0; d <= 3; d++ {
		r := run("precommit", "success", d)
		r.Arm = fmt.Sprintf("precommit_depth_%d", d)
		r.Pass = check(r, refs["success"])
		if r.Pass != (d == 0) {
			t.Errorf("depth mismatch: %+v", r)
		}
		depths = append(depths, r)
	}
	if refs["early_error"].Error != refs["late_error"].Error || refs["early_error"].Status == refs["late_error"].Status {
		t.Error("information collision absent")
	}
	result := map[string]any{"references": refs, "rows": rows, "depths": depths, "passive_error_collision": true}
	b, e := json.Marshal(result)
	if e != nil {
		t.Fatal(e)
	}
	fmt.Println(string(b))
}
