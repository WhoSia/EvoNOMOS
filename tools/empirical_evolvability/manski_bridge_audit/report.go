package main

// InputSHA records one frozen input file and its sha256.
type InputSHA struct {
	Path   string `json:"path"`
	SHA256 string `json:"sha256"`
}

// ManskiBlock is the partial identification result on the eligible field cohort.
type ManskiBlock struct {
	Alpha                   float64        `json:"alpha"`
	Eligible                int            `json:"eligible_cohorts"`
	Eligibility             string         `json:"eligibility_rule"`
	Outcome                 string         `json:"outcome_and_treatment"`
	PooledPoint             Bounds         `json:"pooled_point"`
	PooledPointWidth        float64        `json:"pooled_point_width"`
	PooledPointHasZero      bool           `json:"pooled_point_contains_zero"`
	PooledConservative      Bounds         `json:"pooled_conservative"`
	PooledConservativeWidth float64        `json:"pooled_conservative_width"`
	PooledPlugInATE         float64        `json:"pooled_plug_in_ate"`
	Cohorts                 []CohortResult `json:"cohorts"`
}

// SignRow is one cohort's constructed-threshold sign comparison.
type SignRow struct {
	ID            string  `json:"id"`
	Repo          string  `json:"repo"`
	K             int     `json:"k"`
	RHat          float64 `json:"r_hat"`
	Threshold     float64 `json:"threshold_1_over_k_plus_1"`
	PredictedSign int     `json:"predicted_sign"`
	ObservedSign  int     `json:"observed_sign_delta_q"`
	Label         string  `json:"label"`
}

// SignAgreement summarises the exploratory constructed-vs-field sign check.
type SignAgreement struct {
	Rule     string    `json:"rule"`
	Agree    int       `json:"agree"`
	Disagree int       `json:"disagree"`
	Tie      int       `json:"tie"`
	Rows     []SignRow `json:"rows"`
}

// Check is one pre-registered decision-rule item.
type Check struct {
	Name   string `json:"name"`
	Pass   bool   `json:"pass"`
	Detail string `json:"detail"`
}

// ConstructedGrid records the constructed covariate grid the bridge is tested on.
type ConstructedGrid struct {
	DipCells       int     `json:"dip_cells"`
	CellsTotal     int     `json:"cells_total"`
	K              []int   `json:"k"`
	RMin           float64 `json:"r_min"`
	RMax           float64 `json:"r_max"`
	AnalyticMaxDev float64 `json:"analytic_max_abs_dev"`
	ProtocolCommit string  `json:"protocol_commit"`
}

// AuditReport is the full read-only audit output.
type AuditReport struct {
	Classification  string            `json:"classification"`
	Verdict         string            `json:"verdict"`
	FieldVerdicts   map[string]string `json:"field_verdicts_unchanged"`
	Inputs          []InputSHA        `json:"inputs"`
	Validation      Validation        `json:"validation"`
	ConstructedGrid ConstructedGrid   `json:"constructed_grid"`
	Manski          ManskiBlock       `json:"manski"`
	Support         []SupportResult   `json:"support"`
	SMD             []SMDResult       `json:"smd"`
	LOODeltaQ       LOOResult         `json:"loo_delta_q"`
	LOOBinary       LOOResult         `json:"loo_binary"`
	Sign            SignAgreement     `json:"constructed_sign_agreement"`
	Sensitivity     SensitivityResult `json:"sensitivity"`
	Checks          []Check           `json:"checks"`
	Notes           []string          `json:"notes"`
}
