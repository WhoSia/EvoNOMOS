package main

import (
	"encoding/json"
	"fmt"
	"os"
)

func main() {
	b, err := json.MarshalIndent(runBlocks(), "", "  ")
	if err != nil {
		fmt.Fprintln(os.Stderr, "encode error:", err)
		os.Exit(1)
	}
	fmt.Println(string(b))
}
