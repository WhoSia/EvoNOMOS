package main

import (
	"bytes"
	"encoding/json"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

const repoRoot = "../../.."

func canonical(t *testing.T, data []byte) string {
	t.Helper()
	var v any
	if err := json.Unmarshal(data, &v); err != nil {
		t.Fatal(err)
	}
	b, err := json.Marshal(v)
	if err != nil {
		t.Fatal(err)
	}
	return string(b)
}

func TestGoldenParityDefault(t *testing.T) {
	bundle, _, err := loadBundle(repoRoot)
	if err != nil {
		t.Fatal(err)
	}
	result, err := Validate(bundle, repoRoot, false)
	if err != nil {
		t.Fatal(err)
	}
	got, err := json.MarshalIndent(result, "", "  ")
	if err != nil {
		t.Fatal(err)
	}
	want, err := os.ReadFile(filepath.Join("testdata", "expected_default.json"))
	if err != nil {
		t.Fatal(err)
	}
	if canonical(t, got) != canonical(t, want) {
		t.Fatalf("default output differs from Python golden\n got: %s\nwant: %s", got, want)
	}
	if result.Scripts != 22 || result.Streams != 44 || result.ExternalInputsVerified != 1 || len(result.ExternalInputsUnavailable) != 14 {
		t.Fatalf("unexpected result: %+v", result)
	}
}

func TestGoldenParitySelfTest(t *testing.T) {
	bundle, _, err := loadBundle(repoRoot)
	if err != nil {
		t.Fatal(err)
	}
	result, err := Validate(bundle, repoRoot, false)
	if err != nil {
		t.Fatal(err)
	}
	neg, err := selfTest(repoRoot, false)
	if err != nil {
		t.Fatal(err)
	}
	result.NegativeControlsDetected = neg.NegativeControlsDetected
	got, err := json.MarshalIndent(result, "", "  ")
	if err != nil {
		t.Fatal(err)
	}
	want, err := os.ReadFile(filepath.Join("testdata", "expected_selftest.json"))
	if err != nil {
		t.Fatal(err)
	}
	if canonical(t, got) != canonical(t, want) {
		t.Fatalf("self-test output differs from Python golden\n got: %s\nwant: %s", got, want)
	}
	if result.NegativeControlsDetected == nil || *result.NegativeControlsDetected != 5 {
		t.Fatalf("negative controls: %v", result.NegativeControlsDetected)
	}
}

func TestRequireInputsFails(t *testing.T) {
	bundle, _, err := loadBundle(repoRoot)
	if err != nil {
		t.Fatal(err)
	}
	if _, err := Validate(bundle, repoRoot, true); err == nil {
		t.Fatal("require-inputs must fail when external inputs are absent")
	}
}

func TestCorruptionsRejected(t *testing.T) {
	_, raw, err := loadBundle(repoRoot)
	if err != nil {
		t.Fatal(err)
	}
	cases := []struct {
		name   string
		mutate func(*Bundle)
	}{
		{"schema", func(b *Bundle) { b.Schema = "wrong" }},
		{"source-sha", func(b *Bundle) { b.Results[0].SHA256 = strings.Repeat("0", 64) }},
		{"source-ref", func(b *Bundle) { b.Results[0].SourceRef = "other" }},
		{"claim", func(b *Bundle) { b.Results[0].ClaimIDs = []string{"C9"} }},
		{"falsifier", func(b *Bundle) { b.Results[0].Falsifier = "  " }},
		{"kind", func(b *Bundle) { b.Results[0].Kind = "OTHER" }},
		{"preseal", func(b *Bundle) { b.Results[0].OriginalPreseal.Status = "" }},
		{"command", func(b *Bundle) { b.Results[0].Command = nil }},
		{"stderr-bytes", func(b *Bundle) { b.Results[0].StderrBytes = 99 }},
		{"stdout-json", func(b *Bundle) {
			for i := range b.Results {
				if b.Results[i].StdoutFormat == "json" {
					b.Results[i].Stdout = "{broken"
					b.Results[i].StdoutBytes = len(b.Results[i].Stdout)
					b.Results[i].StdoutSHA256 = shaHex([]byte(b.Results[i].Stdout))
					break
				}
			}
		}},
		{"environment", func(b *Bundle) { delete(b.Environment, "pluggy") }},
		{"clone-exit", func(b *Bundle) {
			for i := range b.Results {
				if b.Results[i].SourcePath == sourcePrefix+"clone_resource.go" {
					b.Results[i].ExitCode = 0
				}
			}
		}},
		{"coverage", func(b *Bundle) { b.Results = b.Results[:21] }},
		{"input-manifest-path", func(b *Bundle) {
			for i := range b.Results {
				if len(b.Results[i].InputManifest) > 0 {
					b.Results[i].InputManifest["../outside.txt"] = InputEntry{GitBlob: "x", SHA256: "y"}
					break
				}
			}
		}},
	}
	for _, c := range cases {
		var b Bundle
		if err := json.Unmarshal(raw, &b); err != nil {
			t.Fatal(err)
		}
		c.mutate(&b)
		if _, err := Validate(&b, repoRoot, false); err == nil {
			t.Fatalf("%s: corruption accepted", c.name)
		}
	}
}

func TestCLIRun(t *testing.T) {
	var out bytes.Buffer
	if err := run([]string{"--root", repoRoot, "--self-test"}, &out); err != nil {
		t.Fatal(err)
	}
	want, err := os.ReadFile(filepath.Join("testdata", "expected_selftest.json"))
	if err != nil {
		t.Fatal(err)
	}
	if canonical(t, out.Bytes()) != canonical(t, want) {
		t.Fatalf("CLI output differs from Python golden")
	}
	if err := run([]string{"--root", repoRoot, "--require-inputs"}, &out); err == nil {
		t.Fatal("CLI require-inputs must fail")
	}
}
