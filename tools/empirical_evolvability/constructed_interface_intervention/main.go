package main

import (
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"flag"
	"fmt"
	"os"
	"time"
)

const classification = "CONSTRUCTED_BENCHMARK — synthetic controlled intervention on generated Go fixtures; not field observational evidence; no claim-gate change (C2 HYPOTHESIS, C5 BLOCKED, LAW-R2 HOLD)"

func main() {
	protoCommit := flag.String("protocol-commit", "", "sealed protocol commit")
	flag.Parse()
	t0 := time.Now()
	cache := costCache{}
	cells, armCosts, flags := runCells(cache)
	beh := behaviorCheck(3, 2)
	preds, failures, summary, closure, foot := evaluate(cells, armCosts, flags, beh)
	if failures == nil {
		failures = []string{}
	}
	allOK := true
	for _, v := range preds {
		if !v {
			allOK = false
		}
	}
	status := "CONSTRUCTED_BENCHMARK pilot — all predictions held"
	if !allOK {
		status = "CONSTRUCTED_BENCHMARK pilot — predictions failed (see failures)"
	}
	proto, err := os.ReadFile("protocol.txt")
	if err != nil {
		panic(err)
	}
	sum := sha256.Sum256(proto)
	doc := resultDoc{
		Experiment:     "constructed_interface_intervention",
		Classification: classification,
		Status:         status,
		ProtocolCommit: *protoCommit,
		ProtocolSHA256: hex.EncodeToString(sum[:]),
		Params: map[string]any{
			"k": kGrid, "m": mGrid, "r": rGrid,
			"replicates": replicates, "events_per_workload": eventsPer,
			"bootstrap": bootstrap, "bootstrap_seed": bootSeed,
			"cells_per_arm": len(kGrid) * len(mGrid) * len(rGrid),
		},
		Predictions: preds,
		Failures:    failures,
		Summary:     summary,
		Cells:       cells,
		ArmCosts:    armCosts,
		Closure:     closure,
		Footprint:   foot,
		Behavior:    beh,
		EventChecks: flags,
		WallMs:      time.Since(t0).Milliseconds(),
	}
	out, err := json.Marshal(doc)
	if err != nil {
		panic(err)
	}
	fmt.Println(string(out))
}
