package main

import (
	"fmt"
	"os"
	"os/exec"
)

// git runs git -C repo args and returns stdout, exiting on failure like check=True.
func git(repo string, args ...string) string {
	cmd := exec.Command("git", append([]string{"-C", repo}, args...)...)
	out, err := cmd.Output()
	if err != nil {
		fmt.Fprintln(os.Stderr, "git:", err)
		os.Exit(1)
	}
	return string(out)
}
