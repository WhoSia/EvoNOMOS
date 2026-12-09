package middleware

import (
	"encoding/json"
	"errors"
	"fmt"
	"net/http"
	"net/http/httptest"
	"testing"
	"time"
)

var errProbe = errors.New("fixture flush error after header commit")

type probe struct {
	h                             http.Header
	code, headers, flushes, bytes int
	fail                          bool
}

func (p *probe) Header() http.Header { return p.h }
func (p *probe) WriteHeader(n int) {
	p.headers++
	if p.code == 0 {
		p.code = n
	}
}
func (p *probe) Write(b []byte) (int, error) {
	if p.code == 0 {
		p.WriteHeader(200)
	}
	p.bytes += len(b)
	return len(b), nil
}
func (p *probe) flush() error {
	if p.code == 0 {
		p.WriteHeader(200)
	}
	p.flushes++
	if p.fail {
		return errProbe
	}
	return nil
}

type both struct{ *probe }

func (w both) Flush()            { _ = w.flush() }
func (w both) FlushError() error { return w.flush() }

type onlyLegacy struct{ *probe }

func (w onlyLegacy) Flush() { _ = w.flush() }

type onlyError struct{ *probe }

func (w onlyError) FlushError() error { return w.flush() }

type tracker struct {
	http.ResponseWriter
	code int
}

func (w *tracker) Status() int                 { return w.code }
func (w *tracker) Unwrap() http.ResponseWriter { return w.ResponseWriter }
func (w *tracker) WriteHeader(n int) {
	if w.code == 0 {
		w.code = n
		w.ResponseWriter.WriteHeader(n)
	}
}
func (w *tracker) Write(b []byte) (int, error) {
	if w.code == 0 {
		w.WriteHeader(200)
	}
	return w.ResponseWriter.Write(b)
}
func (w *tracker) forward() error {
	switch w.ResponseWriter.(type) {
	case http.Flusher, interface{ FlushError() error }:
		if w.code == 0 {
			w.WriteHeader(200)
		}
	}
	return http.NewResponseController(w.ResponseWriter).Flush()
}

type legacyAdapter struct{ *tracker }

func (w legacyAdapter) Flush()            { _ = w.forward() }
func (w legacyAdapter) FlushError() error { return w.forward() }

type errorAdapter struct{ *tracker }

func (w errorAdapter) FlushError() error { return w.forward() }

type alwaysLegacy struct{ *tracker }

func (w alwaysLegacy) Flush() { _ = w.forward() }

type measured interface {
	http.ResponseWriter
	Status() int
}

func makeWriter(arm string, w http.ResponseWriter) measured {
	if arm == "chi" {
		return NewWrapResponseWriter(w, 1)
	}
	t := &tracker{ResponseWriter: w}
	switch arm {
	case "unwrap_only":
		return t
	case "conditional":
		if _, ok := w.(http.Flusher); ok {
			return legacyAdapter{t}
		}
		if _, ok := w.(interface{ FlushError() error }); ok {
			return errorAdapter{t}
		}
		return t
	case "always_legacy":
		return alwaysLegacy{t}
	}
	panic(arm)
}
func classify(err error) string {
	switch {
	case err == nil:
		return "ok"
	case errors.Is(err, errProbe):
		return "sentinel"
	case errors.Is(err, http.ErrNotSupported):
		return "unsupported"
	default:
		return "other"
	}
}

type row struct {
	Arm                                                                                                      string
	Context                                                                                                  string
	Legacy                                                                                                   bool
	Result                                                                                                   string
	StatusBeforeWrite, StatusAfterWrite, HeadersBeforeWrite, HeadersAfterWrite, UnderlyingFlushes, BodyBytes int
	Violations                                                                                               []string
}

func TestFlushScope(t *testing.T) {
	arms := []string{"chi", "unwrap_only", "conditional", "always_legacy"}
	contexts := []string{"both_ok", "both_error", "none", "legacy_only", "error_only"}
	var rows []row
	for _, arm := range arms {
		for _, cx := range contexts {
			p := &probe{h: make(http.Header), fail: cx == "both_error"}
			var base http.ResponseWriter = p
			switch cx {
			case "both_ok", "both_error":
				base = both{p}
			case "legacy_only":
				base = onlyLegacy{p}
			case "error_only":
				base = onlyError{p}
			}
			w := makeWriter(arm, base)
			_, legacy := w.(http.Flusher)
			result := classify(http.NewResponseController(w).Flush())
			r := row{Arm: arm, Context: cx, Legacy: legacy, Result: result, StatusBeforeWrite: w.Status(), HeadersBeforeWrite: p.headers}
			n, e := w.Write([]byte("hello"))
			if n != 5 || e != nil {
				t.Fatal(n, e)
			}
			r.StatusAfterWrite = w.Status()
			r.HeadersAfterWrite = p.headers
			r.UnderlyingFlushes = p.flushes
			r.BodyBytes = p.bytes
			expectedLegacy := cx == "both_ok" || cx == "both_error" || cx == "legacy_only"
			expectedResult := "ok"
			expectedStatus := 200
			expectedBefore := 1
			expectedFlushes := 1
			if cx == "both_error" {
				expectedResult = "sentinel"
			}
			if cx == "none" {
				expectedResult = "unsupported"
				expectedStatus = 0
				expectedBefore = 0
				expectedFlushes = 0
			}
			if legacy != expectedLegacy {
				r.Violations = append(r.Violations, "legacy_capability")
			}
			if result != expectedResult {
				r.Violations = append(r.Violations, "modern_result")
			}
			if r.StatusBeforeWrite != expectedStatus || r.StatusAfterWrite != 200 {
				r.Violations = append(r.Violations, "tracking")
			}
			if r.HeadersBeforeWrite != expectedBefore || r.HeadersAfterWrite != 1 || p.flushes != expectedFlushes || p.bytes != 5 {
				r.Violations = append(r.Violations, "effect_trace")
			}
			rows = append(rows, r)
		}
	}
	// Explicit source predictions and full finite contract oracle, independent of dispatch implementation.
	for _, r := range rows {
		if r.Arm == "conditional" && len(r.Violations) > 0 {
			t.Errorf("conditional violates contract: %+v", r)
		}
		if r.Arm == "unwrap_only" && r.Context != "none" && (r.StatusBeforeWrite != 0 || r.HeadersAfterWrite != 2) {
			t.Errorf("unwrap prediction: %+v", r)
		}
		if r.Arm == "chi" && r.Context == "both_error" && (r.Result != "ok" || r.StatusAfterWrite != 0) {
			t.Errorf("Chi prediction: %+v", r)
		}
		if r.Arm == "always_legacy" && (r.Context == "none" || r.Context == "error_only") && !r.Legacy {
			t.Errorf("unconditional prediction: %+v", r)
		}
	}
	var timeoutResult string
	h := http.TimeoutHandler(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		timeoutResult = classify(http.NewResponseController(w).Flush())
		w.WriteHeader(201)
		_, _ = w.Write([]byte("buffered"))
	}), time.Second, "timeout")
	rec := httptest.NewRecorder()
	h.ServeHTTP(rec, httptest.NewRequest("GET", "/", nil))
	if timeoutResult != "unsupported" || rec.Code != 201 || rec.Body.String() != "buffered" || rec.Flushed {
		t.Errorf("timeout control %s %d %s %v", timeoutResult, rec.Code, rec.Body, rec.Flushed)
	}
	// Compute named contract profiles on the same 20 rows, not a new observation set.
	profiles := map[string][]string{"modern_only": {"modern_result"}, "legacy_only": {"legacy_capability"}, "modern_and_legacy": {"modern_result", "legacy_capability"}, "all": {"legacy_capability", "modern_result", "tracking", "effect_trace"}}
	eligible := map[string][]string{}
	for name, clauses := range profiles {
		for _, arm := range arms {
			ok := true
			for _, r := range rows {
				if r.Arm != arm {
					continue
				}
				for _, v := range r.Violations {
					for _, c := range clauses {
						if v == c {
							ok = false
						}
					}
				}
			}
			if ok {
				eligible[name] = append(eligible[name], arm)
			}
		}
	}
	b, e := json.Marshal(map[string]any{"rows": rows, "eligible": eligible, "timeout": map[string]any{"result": timeoutResult, "status": rec.Code, "body": rec.Body.String(), "flushed": rec.Flushed}})
	if e != nil {
		t.Fatal(e)
	}
	fmt.Println(string(b))
}
