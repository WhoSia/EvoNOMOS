package main

import (
	"encoding/json"
	"flag"
	"fmt"
	"math"
	"os"
)

// FrontierDeltas is the fixed sweep grid 0.00, 0.05, ..., 0.70.
func FrontierDeltas() []float64 {
	var ds []float64
	for d := 0.0; d <= 0.7001; d += 0.05 {
		ds = append(ds, math.Round(d*100)/100)
	}
	return ds
}

func main() {
	py := flag.String("python", "../interface_insertion_cochange/result.json", "Python field scan result.json")
	goScan := flag.String("go", "../interface_insertion_go_cochange/result.json", "Go field scan result.json")
	con := flag.String("constructed", "../constructed_interface_intervention/result.json", "constructed intervention result.json")
	frontier := flag.Bool("frontier", false, "print the MTR(delta) Manski frontier instead of the sealed audit report")
	flag.Parse()
	rep, err := RunAudit(Paths{FieldPy: *py, FieldGo: *goScan, Constructed: *con})
	if err != nil {
		fmt.Fprintln(os.Stderr, "audit error:", err)
		os.Exit(1)
	}
	var out any = rep
	if *frontier {
		out = ManskiFrontierOf(CohortsOf(rep.Manski.Cohorts), FrontierDeltas())
	}
	enc := json.NewEncoder(os.Stdout)
	enc.SetEscapeHTML(false)
	if err := enc.Encode(out); err != nil {
		fmt.Fprintln(os.Stderr, "encode error:", err)
		os.Exit(1)
	}
}
