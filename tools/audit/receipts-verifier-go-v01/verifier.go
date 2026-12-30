// Verify frozen Audit 08 receipts; does not establish scientific validity.
// External inputs may be absent in a repository checkout; use --require-inputs for
// full verification after materializing the pinned input manifest.
//
// This is the Go port of tools/audit/verify_empirical_receipts.py; the Python
// script remains the byte-parity authority.
package main

import (
	"crypto/sha1"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"os"
	"path/filepath"
	"sort"
	"strings"
)

const (
	bundleSchema = "evonomos.audit08.evidence.v1"
	sourcePrefix = "tools/empirical_evolvability/"
	resultScope  = "byte integrity, coverage and declared provenance only; not scientific replication"
	cloneSeal    = "b294653e9d123ef516f478213fc2cb1f91d6a2ff"
)

var expectedScripts = []string{
	"architecture_strategy.mjs", "argouml_revision_audit.mjs", "block_capacity.py",
	"bogner2019_prefix_frontier.mjs", "clone_resource.go", "composition_oracle.mjs",
	"dispatch_builtin_overlap.py", "dispatch_composition.py", "dispatch_environment.py",
	"expression_axes.mjs", "object_algebra_boundary.py", "pluggy_failed_registration.py",
	"pluggy_order.py", "recovery_budget_strategy.mjs", "relational_information.mjs",
	"replace_tail.go", "side_information.py", "sort_contract.go",
	"sqlite_recovery_observation.py", "sqlite_schema_order.mjs",
	"sqlite_transition_court.py", "webshop_policy_quotient.mjs",
}

// Preseal carries the optional original-preseal fields used by the clone check.
type Preseal struct {
	Status string `json:"status"`
	Commit string `json:"commit"`
	Path   string `json:"path"`
	Blob   string `json:"blob"`
}

// InputEntry is one pinned external input with its Git blob and SHA-256.
type InputEntry struct {
	GitBlob string `json:"git_blob"`
	SHA256  string `json:"sha256"`
}

// Row is one replayed script receipt inside the Audit 08 bundle.
type Row struct {
	Kind            string                `json:"kind"`
	SourceRef       string                `json:"source_ref"`
	SourcePath      string                `json:"source_path"`
	GitBlob         string                `json:"git_blob"`
	SHA256          string                `json:"sha256"`
	InputManifest   map[string]InputEntry `json:"input_manifest"`
	Command         []string              `json:"command"`
	StartedUTC      string                `json:"started_utc"`
	EndedUTC        string                `json:"ended_utc"`
	ExitCode        int                   `json:"exit_code"`
	Stdout          string                `json:"stdout"`
	Stderr          string                `json:"stderr"`
	StdoutBytes     int                   `json:"stdout_bytes"`
	StderrBytes     int                   `json:"stderr_bytes"`
	StdoutSHA256    string                `json:"stdout_sha256"`
	StderrSHA256    string                `json:"stderr_sha256"`
	StdoutFormat    string                `json:"stdout_format"`
	ClaimIDs        []string              `json:"claim_ids"`
	Falsifier       string                `json:"falsifier"`
	OriginalPreseal Preseal               `json:"original_preseal"`
}

// Bundle mirrors tools/empirical_evolvability/audit08_results.json.
type Bundle struct {
	Schema    string `json:"schema"`
	ReplayRef string `json:"replay_ref"`
	Coverage  struct {
		ZeroExit int `json:"zero_exit"`
	} `json:"coverage"`
	Environment map[string]json.RawMessage `json:"environment"`
	Results     []Row                      `json:"results"`
}

// Result is the verification summary printed by the CLI.
type Result struct {
	Scripts                   int      `json:"scripts"`
	Streams                   int      `json:"streams"`
	HistoricalPresealVerified int      `json:"historical_preseal_verified"`
	ExternalInputsVerified    int      `json:"external_inputs_verified"`
	ExternalInputsUnavailable []string `json:"external_inputs_unavailable"`
	Scope                     string   `json:"scope"`
	NegativeControlsDetected  *int     `json:"negative_controls_detected,omitempty"`
}

func check(condition bool, message string) error {
	if !condition {
		return fmt.Errorf("%s", message)
	}
	return nil
}

func shaHex(data []byte) string {
	sum := sha256.Sum256(data)
	return hex.EncodeToString(sum[:])
}

func blobHex(data []byte) string {
	h := sha1.New()
	fmt.Fprintf(h, "blob %d\x00", len(data))
	h.Write(data)
	return hex.EncodeToString(h.Sum(nil))
}

// local resolves a bundle-relative path and rejects any path escaping root.
func local(root, path string) (string, error) {
	absRoot, err := filepath.Abs(root)
	if err != nil {
		return "", err
	}
	absRoot = filepath.Clean(absRoot)
	candidate := filepath.Clean(filepath.Join(absRoot, filepath.FromSlash(path)))
	rel, err := filepath.Rel(absRoot, candidate)
	if err != nil || rel == ".." || strings.HasPrefix(rel, ".."+string(filepath.Separator)) || filepath.IsAbs(rel) {
		return "", fmt.Errorf("path escapes root")
	}
	return candidate, nil
}

func truthyRaw(raw json.RawMessage) bool {
	if len(raw) == 0 {
		return false
	}
	var v any
	if err := json.Unmarshal(raw, &v); err != nil {
		return false
	}
	switch t := v.(type) {
	case nil:
		return false
	case bool:
		return t
	case string:
		return t != ""
	case float64:
		return t != 0
	case []any:
		return len(t) > 0
	case map[string]any:
		return len(t) > 0
	}
	return false
}

func readLocal(root, path string) ([]byte, error) {
	full, err := local(root, path)
	if err != nil {
		return nil, err
	}
	return os.ReadFile(full)
}

// Validate checks byte integrity, coverage and declared provenance of one bundle.
func Validate(bundle *Bundle, root string, requireInputs bool) (*Result, error) {
	if err := check(bundle.Schema == bundleSchema, "unknown schema"); err != nil {
		return nil, err
	}
	rows := bundle.Results
	wantPaths := make(map[string]bool, len(expectedScripts))
	for _, name := range expectedScripts {
		wantPaths[sourcePrefix+name] = true
	}
	if len(rows) != len(expectedScripts) {
		return nil, fmt.Errorf("coverage mismatch")
	}
	gotPaths := make(map[string]bool, len(rows))
	for _, r := range rows {
		gotPaths[r.SourcePath] = true
	}
	if len(gotPaths) != len(wantPaths) {
		return nil, fmt.Errorf("coverage mismatch")
	}
	for p := range wantPaths {
		if !gotPaths[p] {
			return nil, fmt.Errorf("coverage mismatch")
		}
	}
	for _, k := range []string{"python", "go", "node", "java", "javac", "platform", "python_sqlite", "pluggy"} {
		if !truthyRaw(bundle.Environment[k]) {
			return nil, fmt.Errorf("environment missing")
		}
	}
	verified := map[string]bool{}
	unavailable := map[string]bool{}
	sources, streams := 0, 0
	for i := range rows {
		r := &rows[i]
		path := r.SourcePath
		if r.SourceRef != bundle.ReplayRef {
			return nil, fmt.Errorf("%s source ref", path)
		}
		data, err := readLocal(root, path)
		if err != nil {
			return nil, err
		}
		if blobHex(data) != r.GitBlob || shaHex(data) != r.SHA256 {
			return nil, fmt.Errorf("%s source mismatch", path)
		}
		sources++
		if len(r.ClaimIDs) == 0 {
			return nil, fmt.Errorf("%s claim mapping missing", path)
		}
		for _, c := range r.ClaimIDs {
			if c != "C1" && c != "C2" && c != "C3" && c != "C4" && c != "C5" {
				return nil, fmt.Errorf("%s claim mapping missing", path)
			}
		}
		if strings.TrimSpace(r.Falsifier) == "" {
			return nil, fmt.Errorf("%s claim mapping missing", path)
		}
		if r.Kind != "POST_OUTCOME_REPLAY_NOT_ORIGINAL_RUN" || r.OriginalPreseal.Status == "" {
			return nil, fmt.Errorf("%s provenance", path)
		}
		if len(r.Command) == 0 || r.StartedUTC == "" || r.EndedUTC == "" {
			return nil, fmt.Errorf("%s missing run metadata", path)
		}
		for _, stream := range []struct {
			name   string
			text   string
			bytes  int
			sha256 string
		}{
			{"stdout", r.Stdout, r.StdoutBytes, r.StdoutSHA256},
			{"stderr", r.Stderr, r.StderrBytes, r.StderrSHA256},
		} {
			raw := []byte(stream.text)
			if len(raw) != stream.bytes || shaHex(raw) != stream.sha256 {
				return nil, fmt.Errorf("%s %s mismatch", path, stream.name)
			}
			streams++
		}
		if r.StdoutFormat == "json" {
			if !json.Valid([]byte(r.Stdout)) {
				return nil, fmt.Errorf("%s stdout json invalid", path)
			}
		}
		for p, m := range r.InputManifest {
			q, err := local(root, p)
			if err != nil {
				return nil, err
			}
			info, statErr := os.Stat(q)
			if statErr != nil || info.IsDir() {
				unavailable[p] = true
				continue
			}
			inData, err := os.ReadFile(q)
			if err != nil {
				return nil, err
			}
			if blobHex(inData) != m.GitBlob || shaHex(inData) != m.SHA256 {
				return nil, fmt.Errorf("%s input mismatch", p)
			}
			verified[p] = true
		}
	}
	var clone *Row
	for i := range rows {
		if rows[i].SourcePath == sourcePrefix+"clone_resource.go" {
			clone = &rows[i]
			break
		}
	}
	if clone == nil {
		return nil, fmt.Errorf("clone row missing")
	}
	seal := clone.OriginalPreseal
	if seal.Commit != cloneSeal {
		return nil, fmt.Errorf("clone seal commit")
	}
	sealData, err := readLocal(root, seal.Path)
	if err != nil {
		return nil, err
	}
	if blobHex(sealData) != seal.Blob {
		return nil, fmt.Errorf("clone seal mismatch")
	}
	if clone.ExitCode == 0 || !strings.Contains(clone.Stdout, "prediction mismatches=5") {
		return nil, fmt.Errorf("lost negative clone result")
	}
	zeroExit := 0
	for i := range rows {
		if rows[i].ExitCode == 0 {
			zeroExit++
		}
	}
	if zeroExit != bundle.Coverage.ZeroExit || bundle.Coverage.ZeroExit != 21 {
		return nil, fmt.Errorf("exit accounting")
	}
	if requireInputs && len(unavailable) > 0 {
		return nil, fmt.Errorf("external inputs missing")
	}
	unavailableList := make([]string, 0, len(unavailable))
	for p := range unavailable {
		unavailableList = append(unavailableList, p)
	}
	sort.Strings(unavailableList)
	return &Result{
		Scripts:                   sources,
		Streams:                   streams,
		HistoricalPresealVerified: 1,
		ExternalInputsVerified:    len(verified),
		ExternalInputsUnavailable: unavailableList,
		Scope:                     resultScope,
	}, nil
}
