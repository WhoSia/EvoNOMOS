package main

import (
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
)

var behaviorSequence = []event{
	{kind: kindSpecific, prov: 0},
	{kind: kindSpecific, prov: 1},
	{kind: kindContract, prov: -1},
	{kind: kindContract, prov: -1},
	{kind: kindContract, prov: -1},
	{kind: kindSpecific, prov: 0},
}

func expectedStdout(k, m int) string {
	var b strings.Builder
	for j := 0; j < k; j++ {
		for i := 0; i < m; i++ {
			for x := -3; x <= 10; x++ {
				v := x
				if v < 0 {
					v = 0
				}
				fmt.Fprintf(&b, "%d %d %d %d\n", j, i, x, (v*(i+1))%97)
			}
		}
	}
	return b.String()
}

func runFixture(arm string, k, m int, st state) (string, error) {
	dir, err := os.MkdirTemp("", "cif-")
	if err != nil {
		return "", err
	}
	defer os.RemoveAll(dir)
	files := render(arm, k, m, st)
	files["go.mod"] = "module fixture\n\ngo 1.23\n"
	for path, src := range files {
		full := filepath.Join(dir, path)
		if err := os.MkdirAll(filepath.Dir(full), 0o755); err != nil {
			return "", err
		}
		if err := os.WriteFile(full, []byte(src), 0o644); err != nil {
			return "", err
		}
	}
	cmd := exec.Command("go", "run", ".")
	cmd.Dir = dir
	out, err := cmd.CombinedOutput()
	return string(out), err
}

// behaviorCheck builds and runs every arm at k=3,m=2 in the initial state and after the fixed
// six-event sequence, and compares stdout with the expected battery.
func behaviorCheck(k, m int) behaviorOut {
	res := behaviorOut{OK: true, K: k, M: m}
	want := expectedStdout(k, m)
	for _, arm := range arms {
		st := initialState(m)
		for phase := 0; phase < 2; phase++ {
			if phase == 1 {
				for _, ev := range behaviorSequence {
					apply(&st, ev)
				}
			}
			out, err := runFixture(arm, k, m, st)
			res.Checks++
			if err != nil || out != want {
				res.OK = false
				res.Detail = append(res.Detail, fmt.Sprintf("%s phase %d: err=%v", arm, phase, err))
			}
		}
	}
	return res
}
