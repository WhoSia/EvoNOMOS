package main

type cellOut struct {
	Comp     string   `json:"comp"`
	K        int      `json:"k"`
	M        int      `json:"m"`
	R        float64  `json:"r"`
	Analytic float64  `json:"analytic"`
	Edit     ci       `json:"edit"`
	Decls    ci       `json:"decls"`
	Tokens   ci       `json:"tokens"`
	SpecEdit *float64 `json:"spec_edit,omitempty"`
	ConEdit  *float64 `json:"con_edit,omitempty"`
	SpecTok  *float64 `json:"spec_token,omitempty"`
	ConTok   *float64 `json:"con_token,omitempty"`
	SpecN    int      `json:"spec_n"`
	ConN     int      `json:"con_n"`
}

type armSpecOut struct {
	Arm      string   `json:"arm"`
	K        int      `json:"k"`
	M        int      `json:"m"`
	R        float64  `json:"r"`
	SpecEdit *float64 `json:"spec_edit,omitempty"`
	ConEdit  *float64 `json:"con_edit,omitempty"`
	SpecTok  *float64 `json:"spec_token,omitempty"`
	ConTok   *float64 `json:"con_token,omitempty"`
}

type compSummary struct {
	CreditedEdit   int               `json:"credited_cells_edit"`
	CreditedDecls  int               `json:"credited_cells_decls"`
	CreditedTokens int               `json:"credited_cells_tokens"`
	MaxAbsDevEdit  float64           `json:"max_abs_dev_edit"`
	FirstMeanNeg   map[string]string `json:"first_r_mean_neg"`
	FirstCredited  map[string]string `json:"first_r_credited"`
}

type behaviorOut struct {
	OK     bool     `json:"ok"`
	Checks int      `json:"checks"`
	K      int      `json:"k"`
	M      int      `json:"m"`
	Detail []string `json:"detail,omitempty"`
}

type checkFlags struct {
	Events              int `json:"events_checked"`
	EditCountMismatch   int `json:"edit_count_mismatch"`
	PlaceboViolations   int `json:"placebo_violations"`
	DeclEqEditViolation int `json:"decl_eq_edit_violations"`
}

type resultDoc struct {
	Experiment     string                              `json:"experiment"`
	Classification string                              `json:"classification"`
	Status         string                              `json:"status"`
	ProtocolCommit string                              `json:"protocol_commit"`
	ProtocolSHA256 string                              `json:"protocol_sha256"`
	Params         map[string]any                      `json:"params"`
	Predictions    map[string]bool                     `json:"predictions"`
	Failures       []string                            `json:"failures"`
	Summary        map[string]compSummary              `json:"summary"`
	Cells          []cellOut                           `json:"cells"`
	ArmCosts       []armSpecOut                        `json:"arm_costs"`
	Closure        map[string]map[string]closureResult `json:"closure"`
	Footprint      map[string]map[string]int           `json:"intervention_footprint"`
	Behavior       behaviorOut                         `json:"behavior"`
	EventChecks    checkFlags                          `json:"event_checks"`
	WallMs         int64                               `json:"wall_ms"`
}
