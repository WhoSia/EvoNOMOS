package main

// Import is one alias of an ast.Import ("import") or ast.ImportFrom ("from") node.
// Depth is the AST depth of the statement (for BFS import order as in ast.walk).
type Import struct {
	Kind   string
	Module string
	Name   string
	Asname string
	Level  int
	Depth  int
}

// ClassDef is a top-level class statement with its dotted base names.
type ClassDef struct {
	Name  string
	Bases []string
}

// FileInfo mirrors the dict K1.parse returns: imports, iface names, classes, sigs.
type FileInfo struct {
	Imports []Import
	Ifaces  map[string]bool
	Classes []ClassDef
	Sigs    map[string]bool
}

// Expr is the small expression summary the parser needs for dotted names,
// string constants and assignment target checks.
type Expr struct {
	Kind         byte // 'n' name, 'a' attr, 's' subscript, 'c' call, 't' tuple, 'l' list, 'p' starred, 'x' other
	Name         string
	Attr         string
	Val          *Expr
	Elems        []*Expr
	StrConst     bool
	BytesConst   bool
	FStr         bool
	KeywordConst bool
}

// Stmt summarizes a statement for docstring, raise and method checks.
type Stmt struct {
	Kind      byte // 'o' other, 'e' expression, 'r' raise, 'd' def
	StrConst  bool
	HasExc    bool
	ExcDotted string
	Def       *DefInfo
}

// DefInfo carries what the class-body interface checks need from a function definition.
type DefInfo struct {
	Name       string
	Params     paramInfo
	Decorators []*Expr
	Body       []Stmt
}

// Intervention is one detected interface insertion with its control set.
type Intervention struct {
	Commit      string   `json:"commit"`
	Index       int      `json:"index"`
	Provider    string   `json:"provider"`
	Interfaces  []string `json:"interfaces"`
	Clients     []string `json:"clients"`
	Control     []string `json:"-"`
	Repo        string   `json:"repo"`
	Before      []Event  `json:"before"`
	After       []Event  `json:"after"`
	Stats       *Stats   `json:"stats"`
	ControlSize int      `json:"control_size"`
}

// Event is one window commit that modified the provider.
type Event struct {
	Commit   string   `json:"commit"`
	Class    string   `json:"class"`
	Cost     int      `json:"cost"`
	CtrlRate *float64 `json:"ctrl_rate"`
}
