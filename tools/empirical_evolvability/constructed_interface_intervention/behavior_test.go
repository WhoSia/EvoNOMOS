package main

import (
	"os/exec"
	"testing"
)

func TestBehaviorEquivalence(t *testing.T) {
	if testing.Short() {
		t.Skip("skipping go run behavior check in short mode")
	}
	if _, err := exec.LookPath("go"); err != nil {
		t.Skip("go toolchain not in PATH")
	}
	res := behaviorCheck(3, 2)
	if !res.OK {
		t.Fatalf("behavior mismatch: %v", res.Detail)
	}
	if res.Checks != 8 {
		t.Fatalf("checks=%d want 8", res.Checks)
	}
}

func TestExpectedStdoutShape(t *testing.T) {
	out := expectedStdout(2, 2)
	lines := 0
	for _, ch := range out {
		if ch == '\n' {
			lines++
		}
	}
	if lines != 2*2*14 {
		t.Fatalf("lines=%d want %d", lines, 2*2*14)
	}
}
