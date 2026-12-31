package main

import (
	"reflect"
	"testing"
)

func TestDetectWindowsOnSyntheticHistory(t *testing.T) {
	repo := newRepo(t)
	must := func(err error) {
		if err != nil {
			t.Fatal(err)
		}
	}
	prov := func(body string) string {
		return "package prov\n\ntype Prov struct{}\n\nfunc (p *Prov) Run(x int) int { return " + body + " }\n"
	}
	impA := "package a\n\nimport _ \"github.com/example/t/prov\"\n"
	impB := "package b\n\nimport _ \"github.com/example/t/prov\"\n"
	commitFiles(t, repo, "init", map[string]string{
		"go.mod":         "module github.com/example/t\n\ngo 1.23\n",
		"prov/prov.go":   prov("x"),
		"a/a.go":         impA,
		"b/b.go":         impB,
		"other/other.go": "package other\n\nconst X = 1\n",
	})
	for i := 0; i < 3; i++ {
		commitFiles(t, repo, "b", map[string]string{
			"prov/prov.go": prov("x + 1*" + string(rune('0'+i))),
			"a/a.go":       impA + "// " + string(rune('0'+i)) + "\n",
		})
	}
	intervention := commitFiles(t, repo, "insert", map[string]string{
		"iface/iface.go": "package iface\n\ntype Runner interface {\n\tRun(x int) int\n}\n",
	})
	for i := 0; i < 3; i++ {
		commitFiles(t, repo, "a", map[string]string{
			"prov/prov.go": prov("x * 2 + " + string(rune('0'+i))),
		})
	}
	commitFiles(t, repo, "c", map[string]string{
		"prov/prov.go": prov("x") + "\nfunc (p *Prov) More() {}\n",
		"b/b.go":       impB + "// c\n",
	})
	blobs, err := NewBlobs(repo)
	must(err)
	defer blobs.Close()
	hist, err := History(repo)
	must(err)
	if len(hist) != 8 {
		t.Fatalf("history size %d", len(hist))
	}
	ivs, err := Detect(repo, "t", "github.com/example/t", blobs, hist)
	must(err)
	if len(ivs) != 1 {
		t.Fatalf("interventions %d", len(ivs))
	}
	iv := ivs[0]
	if iv.Commit != intervention || iv.Provider != "prov" || !reflect.DeepEqual(iv.Interfaces, []string{"iface|Runner"}) {
		t.Fatalf("intervention %+v", iv)
	}
	if !reflect.DeepEqual(iv.Clients, []string{"a", "b"}) || !reflect.DeepEqual(iv.Control, []string{"other"}) {
		t.Fatalf("clients %v control %v", iv.Clients, iv.Control)
	}
	FillWindows(repo, blobs, hist, iv)
	if len(iv.Before) != 3 || len(iv.After) != 4 {
		t.Fatalf("window sizes before=%d after=%d", len(iv.Before), len(iv.After))
	}
	for _, e := range iv.Before {
		if e.Class != "specific" || e.Cost != 1 || e.CtrlRate == nil || *e.CtrlRate != 0 {
			t.Fatalf("before event %+v", e)
		}
	}
	for i, e := range iv.After {
		want := "specific"
		if i == 3 {
			want = "contract"
		}
		if e.Class != want {
			t.Fatalf("after event %d class %s", i, e.Class)
		}
	}
	if iv.After[3].Cost != 1 || iv.After[0].Cost != 0 {
		t.Fatalf("after costs %+v", iv.After)
	}
	summary := analyze(ivs)
	if summary["eligible"] != 1 || summary["verdict_H1"] != "INSUFFICIENT_COHORT" {
		t.Fatalf("summary %v", summary)
	}
	st := iv.Stats
	if st["n_before_specific"] != 3 || st["n_after_specific"] != 3 || st["n_after_contract"] != 1 {
		t.Fatalf("stats %v", st)
	}
	if q := st["q_before_specific"].(*float64); *q != 0.5 {
		t.Fatalf("q_before_specific %v", *q)
	}
	if q := st["q_after_specific"].(*float64); *q != 0 {
		t.Fatalf("q_after_specific %v", *q)
	}
}
