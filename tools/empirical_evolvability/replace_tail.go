// Historical shrinking Replace branches, transcribed from go1.21.0 and go1.22.0.
// Native current standard library comparison; not execution of historical toolchains.
package main

import (
	"fmt"
	"runtime"
	"slices"
)

func historical(s []int, i, j int, v []int, clearMiddle bool) []int {
	if !(0 <= i && i < j && j <= len(s) && len(v) < j-i) {
		panic("fixture restricted to valid shrinking replacements")
	}
	if j == len(s) {
		return append(s[:i], v...)
	}
	tot := i + len(v) + len(s[j:])
	r := s[:tot]
	copy(r[i:], v)
	copy(r[i+len(v):], s[j:])
	if clearMiddle {
		clear(s[tot:])
	}
	return r
}
func allZero(s []int) bool {
	for _, v := range s {
		if v != 0 {
			return false
		}
	}
	return true
}
func main() {
	var cases, suffix, oldBad, midBad, nativeBad int
	for n := 1; n <= 8; n++ {
		for extra := 0; extra <= 2; extra++ {
			for i := 0; i < n; i++ {
				for j := i + 1; j <= n; j++ {
					for k := 0; k < j-i; k++ {
						cases++
						if j == n {
							suffix++
						}
						init := make([]int, n+extra)
						for p := range init {
							init[p] = p + 1
						}
						v := make([]int, k)
						for p := range v {
							v[p] = 100 + p
						}
						want := append(slices.Clone(init[:i]), v...)
						want = append(want, init[j:n]...)
						for mode := 0; mode < 3; mode++ {
							a := slices.Clone(init)
							var r []int
							if mode == 2 {
								r = slices.Replace(a[:n], i, j, v...)
							} else {
								r = historical(a[:n], i, j, v, mode == 1)
							}
							if !slices.Equal(r, want) || !slices.Equal(a[n:], init[n:]) {
								panic("prefix/spare-capacity mismatch")
							}
							bad := !allZero(a[len(r):n])
							pred := mode == 0 || (mode == 1 && j == n)
							if bad != pred {
								panic("prediction mismatch")
							}
							if bad {
								switch mode {
								case 0:
									oldBad++
								case 1:
									midBad++
								case 2:
									nativeBad++
								}
							}
						}
					}
				}
			}
		}
	}
	fmt.Printf("%s cases=%d suffix=%d old_fail=%d intermediate_fail=%d native_fail=%d\n", runtime.Version(), cases, suffix, oldBad, midBad, nativeBad)
}
