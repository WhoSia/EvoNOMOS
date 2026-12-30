package main

import (
	"encoding/json"
	"errors"
	"flag"
	"fmt"
	"io"
	"os"
	"strings"
)

const (
	frontierScope    = "declared finite graph only"
	permissionsScope = "declared finite graph; hypothetical rights, not actual approval"
	budgetScope      = "declared finite graph; hypothetical rights only"
)

type frontierOutput struct {
	Goal   string                 `json:"goal"`
	Scope  string                 `json:"scope"`
	States map[string]FrontierRow `json:"states"`
}

type permissionsOutput struct {
	Scope   string       `json:"scope"`
	Options []PermOption `json:"options"`
}

type budgetOutput struct {
	Scope  string        `json:"scope"`
	Option *BudgetOption `json:"option"`
}

type multiFlag []string

func (m *multiFlag) String() string { return strings.Join(*m, ",") }
func (m *multiFlag) Set(v string) error {
	*m = append(*m, v)
	return nil
}

func emitJSON(w io.Writer, v any) error {
	b, err := json.MarshalIndent(v, "", "  ")
	if err != nil {
		return err
	}
	_, err = fmt.Fprintf(w, "%s\n", b)
	return err
}

func loadModel(path string) (*Model, error) {
	data, err := os.ReadFile(path)
	if err != nil {
		return nil, err
	}
	return parseModel(data)
}

func runFrontier(args []string, w io.Writer) error {
	if len(args) != 2 {
		return errors.New("usage: frontier <model.json> <goal>")
	}
	m, err := loadModel(args[0])
	if err != nil {
		return err
	}
	g := buildGraph(m)
	goal := args[1]
	result := Frontier(g, goal)
	if err := Verify(g, goal, result); err != nil {
		return err
	}
	return emitJSON(w, frontierOutput{Goal: goal, Scope: frontierScope, States: result})
}

func parseCandidatesAndBudget(args []string, needBudget bool) ([]string, int, []string, error) {
	fs := flag.NewFlagSet("repair", flag.ContinueOnError)
	fs.SetOutput(io.Discard)
	var candidates multiFlag
	fs.Var(&candidates, "candidate-owner", "hypothetical additional owner (repeatable)")
	maxOwners := -1
	fs.IntVar(&maxOwners, "max-additional-owners", -1, "budget on distinct additional owners")
	// Allow flags in any position by pulling them out before positional args.
	positional := make([]string, 0, 3)
	flagArgs := make([]string, 0, len(args))
	for i := 0; i < len(args); i++ {
		a := args[i]
		if strings.HasPrefix(a, "--candidate-owner=") || strings.HasPrefix(a, "-candidate-owner=") {
			flagArgs = append(flagArgs, a)
		} else if a == "--candidate-owner" || a == "-candidate-owner" {
			if i+1 >= len(args) {
				return nil, 0, nil, fmt.Errorf("flag needs an argument: %s", a)
			}
			flagArgs = append(flagArgs, a, args[i+1])
			i++
		} else if strings.HasPrefix(a, "--max-additional-owners=") {
			flagArgs = append(flagArgs, a)
		} else if a == "--max-additional-owners" {
			if i+1 >= len(args) {
				return nil, 0, nil, fmt.Errorf("flag needs an argument: %s", a)
			}
			flagArgs = append(flagArgs, a, args[i+1])
			i++
		} else if strings.HasPrefix(a, "-") && len(a) > 1 {
			flagArgs = append(flagArgs, a)
		} else {
			positional = append(positional, a)
		}
	}
	if err := fs.Parse(flagArgs); err != nil {
		return nil, 0, nil, err
	}
	if needBudget {
		found := false
		fs.Visit(func(f *flag.Flag) {
			if f.Name == "max-additional-owners" {
				found = true
			}
		})
		if !found {
			return nil, 0, nil, errors.New("--max-additional-owners is required")
		}
	}
	return candidates, maxOwners, positional, nil
}

func runPermissions(args []string, w io.Writer) error {
	candidates, _, positional, err := parseCandidatesAndBudget(args, false)
	if err != nil {
		return err
	}
	if len(positional) != 3 {
		return errors.New("usage: permissions <model.json> <start> <goal> [--candidate-owner NAME]...")
	}
	m, err := loadModel(positional[0])
	if err != nil {
		return err
	}
	options, err := Options(m, positional[1], positional[2], candidates)
	if err != nil {
		return err
	}
	if options == nil {
		options = []PermOption{}
	}
	return emitJSON(w, permissionsOutput{Scope: permissionsScope, Options: options})
}

func runBudget(args []string, w io.Writer) error {
	candidates, budget, positional, err := parseCandidatesAndBudget(args, true)
	if err != nil {
		return err
	}
	if len(positional) != 3 {
		return errors.New("usage: budget <model.json> <start> <goal> --max-additional-owners N [--candidate-owner NAME]...")
	}
	m, err := loadModel(positional[0])
	if err != nil {
		return err
	}
	option, err := Best(m, positional[1], positional[2], candidates, budget, true)
	if err != nil {
		return err
	}
	return emitJSON(w, budgetOutput{Scope: budgetScope, Option: option})
}

func run(args []string, stdout io.Writer) error {
	if len(args) == 0 {
		return errors.New("usage: repair-frontier-v01 <frontier|permissions|budget> ...")
	}
	switch args[0] {
	case "frontier":
		return runFrontier(args[1:], stdout)
	case "permissions":
		return runPermissions(args[1:], stdout)
	case "budget":
		return runBudget(args[1:], stdout)
	default:
		return fmt.Errorf("unknown command %q", args[0])
	}
}

func main() {
	if err := run(os.Args[1:], os.Stdout); err != nil {
		fmt.Fprintf(os.Stderr, "repair-frontier-v01: error: %v\n", err)
		os.Exit(2)
	}
}
