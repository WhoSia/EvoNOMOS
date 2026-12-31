package main

func powInt(b, e int) int {
	r := 1
	for i := 0; i < e; i++ {
		r *= b
	}
	return r
}

// runBlocks reproduces block_capacity.py:run; assertions become panics.
func runBlocks() []blockRow {
	if !thetaCertificate() {
		panic("theta certificate failed")
	}
	var rows []blockRow
	for _, m := range []int{1, 2} {
		n := 2 * m
		vertices, classes := powInt(5, n), powInt(5, m)
		groups := map[int][][]int{}
		for idx := 0; idx < vertices; idx++ {
			w := decodeWord(idx, n)
			key := colorCode(w)
			groups[key] = append(groups[key], w)
		}
		if len(groups) != classes {
			panic("color class count")
		}
		pairs := 0
		for _, g := range groups {
			if len(g) != classes {
				panic("color class size")
			}
			for i := 0; i < len(g); i++ {
				for j := i + 1; j < len(g); j++ {
					if adjacent(g[i], g[j]) {
						panic("adjacent pair inside a color class")
					}
				}
			}
			pairs += len(g) * (len(g) - 1) / 2
		}
		rows = append(rows, blockRow{Block: n, Vertices: vertices, Colors: len(groups),
			IndependentWitness: classes, WithinColorPairs: pairs,
			IndependentCoordinateColors: powInt(3, n)})
	}
	return rows
}
