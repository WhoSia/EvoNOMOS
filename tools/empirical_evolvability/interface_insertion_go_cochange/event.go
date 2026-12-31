package main

// Event is one provider-modifying commit inside a window.
type Event struct {
	Commit   string   `json:"commit"`
	Class    string   `json:"class"`
	Cost     int      `json:"cost"`
	CtrlRate *float64 `json:"ctrl_rate"`
}

// Intervention is a provider package that starts satisfying an interface from
// another package at one commit, with its frozen client and control sets.
type Intervention struct {
	Repo        string         `json:"repo"`
	Commit      string         `json:"commit"`
	Index       int            `json:"index"`
	Provider    string         `json:"provider"`
	Interfaces  []string       `json:"interfaces"`
	IfaceDirs   []string       `json:"-"`
	Clients     []string       `json:"clients"`
	Control     []string       `json:"-"`
	ControlSize int            `json:"control_size"`
	Before      []Event        `json:"before"`
	After       []Event        `json:"after"`
	Stats       map[string]any `json:"stats,omitempty"`
}
