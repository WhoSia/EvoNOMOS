package main

import (
	"fmt"
	"runtime"
	"slices"
)

type clone func([]byte) []byte

func historical(s []byte) []byte { return append(s[:0:0], s...) }
func nilAppend(s []byte) []byte  { return append([]byte(nil), s...) }
func guarded(s []byte) []byte {
	if s == nil {
		return nil
	}
	return append([]byte{}, s...)
}
func native(s []byte) []byte { return slices.Clone(s) }
func heap() int64 {
	runtime.GC()
	runtime.GC()
	var m runtime.MemStats
	runtime.ReadMemStats(&m)
	return int64(m.HeapAlloc)
}
func measure(f clone) int64 {
	before := heap()
	var results [][]byte
	for i := 0; i < 8; i++ {
		a := make([]byte, 2*1024*1024)
		a[0] = byte(i + 1)
		results = append(results, f(a[:0]))
	}
	after := heap()
	runtime.KeepAlive(results)
	return after - before
}
func main() {
	fmt.Println(runtime.Version())
	failures := 0
	for _, x := range []struct {
		name                  string
		f                     clone
		wantEmpty, wantRetain bool
	}{{"historical", historical, true, true}, {"nilAppend", nilAppend, false, false}, {"guarded", guarded, true, false}, {"native", native, true, false}} {
		nilOK := x.f(nil) == nil
		emptyOK := x.f(make([]byte, 0)) != nil
		orig := []byte{1, 2, 3}
		result := x.f(orig)
		contentsOK := slices.Equal(orig, result)
		result[0] = 9
		independent := orig[0] == 1
		if !nilOK || emptyOK != x.wantEmpty || !contentsOK || !independent {
			failures++
		}
		fmt.Printf("%s nil=%t nonnilEmpty=%t contents=%t independent=%t heapDeltaBytes=", x.name, nilOK, emptyOK, contentsOK, independent)
		for i := 0; i < 5; i++ {
			d := measure(x.f)
			fmt.Printf(" %d", d)
			if (d > 8388608) != x.wantRetain || d == 8388608 {
				failures++
			}
		}
		fmt.Println()
	}
	fmt.Printf("prediction mismatches=%d\n", failures)
	if failures > 0 {
		panic("frozen prediction mismatch")
	}
}
