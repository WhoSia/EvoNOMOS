package main

import (
	"encoding/json"
	"flag"
	"fmt"
	"os"
)

func main() {
	py := flag.String("python", "../interface_insertion_cochange/result.json", "Python field scan result.json")
	goScan := flag.String("go", "../interface_insertion_go_cochange/result.json", "Go field scan result.json")
	con := flag.String("constructed", "../constructed_interface_intervention/result.json", "constructed intervention result.json")
	flag.Parse()
	rep, err := RunAudit(Paths{FieldPy: *py, FieldGo: *goScan, Constructed: *con})
	if err != nil {
		fmt.Fprintln(os.Stderr, "audit error:", err)
		os.Exit(1)
	}
	enc := json.NewEncoder(os.Stdout)
	enc.SetEscapeHTML(false)
	if err := enc.Encode(rep); err != nil {
		fmt.Fprintln(os.Stderr, "encode error:", err)
		os.Exit(1)
	}
}
