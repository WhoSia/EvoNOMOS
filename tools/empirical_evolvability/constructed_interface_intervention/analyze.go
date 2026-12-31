package main

var compOrder = []string{"dip-concrete", "over-concrete", "placebo-concrete", "over-dip"}

var compPairs = map[string][2]string{
	"dip-concrete":     {armDip, armConcrete},
	"over-concrete":    {armOver, armConcrete},
	"placebo-concrete": {armPlacebo, armConcrete},
	"over-dip":         {armOver, armDip},
}

func analyticEdit(comp string, k int, r float64) float64 {
	switch comp {
	case "dip-concrete":
		return 1 - r*float64(k+1)
	case "over-concrete":
		return float64(k+1) - r*float64(2*k+1)
	case "placebo-concrete":
		return 0
	default:
		return (1 - r) * float64(k)
	}
}

func predFiles(arm string, k, m, kind int) int {
	if kind == kindSpecific {
		if arm == armConcrete || arm == armPlacebo {
			return k + 1
		}
		return 1
	}
	switch arm {
	case armConcrete, armPlacebo:
		return m + k
	case armDip:
		return m + k + 1
	default:
		return m + 2*k + 1
	}
}

type vecSet struct {
	edit, decls, tokens []float64
}

type classAcc struct {
	edit, tok float64
	n         int
}

type triple struct{ e, d, t float64 }

func opt(x float64, n int) *float64 {
	if n == 0 {
		return nil
	}
	v := round4(x / float64(n))
	return &v
}

func runCells(cache costCache) ([]cellOut, []armSpecOut, checkFlags) {
	var flags checkFlags
	cells := []cellOut{}
	armCosts := []armSpecOut{}
	for _, k := range kGrid {
		for _, m := range mGrid {
			for _, r := range rGrid {
				c, a, f := runOneCell(cache, k, m, r)
				cells = append(cells, c...)
				armCosts = append(armCosts, a...)
				flags.Events += f.Events
				flags.EditCountMismatch += f.EditCountMismatch
				flags.PlaceboViolations += f.PlaceboViolations
				flags.DeclEqEditViolation += f.DeclEqEditViolation
			}
		}
	}
	return cells, armCosts, flags
}
