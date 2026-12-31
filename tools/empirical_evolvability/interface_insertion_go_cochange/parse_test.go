package main

import (
	"reflect"
	"testing"
)

func TestParseGoShapes(t *testing.T) {
	src := []byte(`package p

import (
	"fmt"
	"io"
)

type Runner interface {
	Run(x int) error
}

type Combined interface {
	io.Reader
	Extra()
}

type Box[T any] struct{}

type Boxed[T any] interface {
	Get() T
}

type Prov struct{}

func (p *Prov) Run(x int) error { fmt.Println(x); return nil }

func (p Prov) String() string { return "" }

func Exported(a int) (int, error) { return a, nil }

func hidden() {}

type Alias = Prov
`)
	fi := ParseGo(src)
	if fi == nil {
		t.Fatal("ParseGo returned nil")
	}
	if !reflect.DeepEqual(fi.Imports, []string{"fmt", "io"}) {
		t.Fatalf("imports %v", fi.Imports)
	}
	if got := fi.Ifaces["Runner"]; !reflect.DeepEqual(got, map[string]string{"Run": "(int)->error"}) {
		t.Fatalf("Runner methods %v", got)
	}
	if _, ok := fi.Ifaces["Combined"]; ok {
		t.Fatal("embedded interface must be skipped")
	}
	if _, ok := fi.Ifaces["Boxed"]; ok {
		t.Fatal("generic interface must be skipped")
	}
	if !fi.Types["Prov"] || !fi.Types["Alias"] {
		t.Fatalf("types %v", fi.Types)
	}
	if _, ok := fi.Types["Box"]; ok {
		t.Fatal("generic type must be skipped")
	}
	if got := fi.Methods["Prov"]; !reflect.DeepEqual(got, map[string]string{"Run": "(int)->error", "String": "()->string"}) {
		t.Fatalf("Prov methods %v", got)
	}
	wantExports := []string{"func Exported(int)->(int,error)", "method Prov.Run(int)->error", "method Prov.String()->string",
		"type Alias other", "type Box struct", "type Boxed interface", "type Combined interface", "type Prov struct", "type Runner interface"}
	if !reflect.DeepEqual(fi.Exports, wantExports) {
		t.Fatalf("exports %v", fi.Exports)
	}
	if ParseGo([]byte("not go")) != nil {
		t.Fatal("unparseable source must return nil")
	}
}

func TestShapeKeyStable(t *testing.T) {
	a := ParseGo([]byte("package p\n\ntype P struct{}\n\nfunc (p P) Run(x int) int { return x }\n"))
	b := ParseGo([]byte("package p\n\ntype P struct{}\n\nfunc (p P) Run(x int) int { return x + 1 }\n"))
	c := ParseGo([]byte("package p\n\ntype P struct{}\n\nfunc (p P) Run(x int) int { return x }\n\nfunc (p P) More() {}\n"))
	if shapeKey(a) != shapeKey(b) {
		t.Fatal("body-only change must keep the shape key")
	}
	if shapeKey(a) == shapeKey(c) {
		t.Fatal("added method must change the shape key")
	}
}
