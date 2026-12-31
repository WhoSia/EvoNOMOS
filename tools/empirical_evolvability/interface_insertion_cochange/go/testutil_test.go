package main

import (
	"os"
	"os/exec"
	"path/filepath"
	"testing"
)

func sh(t *testing.T, repo string, args ...string) {
	t.Helper()
	cmd := exec.Command("git", append([]string{"-C", repo}, args...)...)
	if out, err := cmd.CombinedOutput(); err != nil {
		t.Fatalf("git %v: %v %s", args, err, out)
	}
}

func commitFiles(t *testing.T, repo string, files map[string]string, msg string) {
	t.Helper()
	for name, text := range files {
		p := filepath.Join(repo, name)
		if err := os.MkdirAll(filepath.Dir(p), 0o755); err != nil {
			t.Fatal(err)
		}
		if err := os.WriteFile(p, []byte(text), 0o644); err != nil {
			t.Fatal(err)
		}
	}
	sh(t, repo, "add", "-A")
	sh(t, repo, "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false",
		"commit", "-qm", msg)
}

// buildSyntheticRepo replays the tiny history used by the Python test_run.py.
func buildSyntheticRepo(t *testing.T) string {
	t.Helper()
	repo := t.TempDir()
	sh(t, repo, "init", "-q")
	commitFiles(t, repo, map[string]string{
		"pkg/__init__.py": "",
		"pkg/prov.py":     "class Prov:\n    def run(self, x):\n        return x\n",
		"pkg/a.py":        "from pkg.prov import Prov\n",
		"pkg/b.py":        "from pkg.prov import Prov\n",
		"pkg/other.py":    "X = 1\n",
	}, "init")
	for i := 0; i < 3; i++ {
		commitFiles(t, repo, map[string]string{
			"pkg/prov.py": "class Prov:\n    def run(self, x):\n        return x + " + string(rune('0'+i)) + "\n",
			"pkg/a.py":    "from pkg.prov import Prov\n# " + string(rune('0'+i)) + "\n",
		}, "b")
	}
	commitFiles(t, repo, map[string]string{
		"pkg/iface.py": "import abc\nclass Runner(abc.ABC):\n    @abc.abstractmethod\n" +
			"    def run(self, x):\n        ...\n",
		"pkg/prov.py": "from pkg.iface import Runner\nclass Prov(Runner):\n    def run(self, x):\n" +
			"        return x\n",
	}, "insert")
	for i := 0; i < 3; i++ {
		commitFiles(t, repo, map[string]string{
			"pkg/prov.py": "from pkg.iface import Runner\nclass Prov(Runner):\n    def run(self, x):\n" +
				"        return x * " + string(rune('2'+i)) + "\n",
		}, "a")
	}
	commitFiles(t, repo, map[string]string{
		"pkg/prov.py": "from pkg.iface import Runner\nclass Prov(Runner):\n    def run(self, x):\n" +
			"        return x\n    def more(self):\n        pass\n",
		"pkg/b.py": "from pkg.prov import Prov\n# more\n",
	}, "c")
	return repo
}

func mustBlobs(t *testing.T, repo string) *Blobs {
	t.Helper()
	b, err := NewBlobs(repo)
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(b.Close)
	return b
}
