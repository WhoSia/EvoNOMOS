# Blind selection criteria — protocol draft, not a selected cohort
Freeze this file and the discovery manifest before queries. The selector must be
independent of outcome readers; one agent cannot certify its own prior blindness.
Population: public non-archived Python, Rust, TypeScript repositories, at cutoff
2025-12-31, >=1000 stars as recorded at discovery (current stars are not historical
stars), >=500 first-parent commits through cutoff, and a repository test suite at
the baseline. Capture API timestamp and missing metrics; no imputation.
Sampling frame: GitHub API enumeration per language sorted by immutable repository
numeric ID, deduplicate by ID, exclude forks and repositories already exposed in
EvoNOMOS or by implementers. Freeze a complete paginated manifest before sampling;
if search caps prevent complete enumeration, HOLD rather than claim random sampling.
Draw 3 repositories using fixed seed 20270101 and sorted ID list, without replacement;
take next entries for explicit eligibility failure, recording every exclusion.
Interface candidates: blinded selector sees only commit metadata through cutoff;
query case-insensitive titles for add/introduce plus interface/protocol/trait.
Order matching commits by author timestamp then full SHA; examine pre-commit source
and interface-introduction diff only to determine provider, clients and test suite.
If no genuine introduction or contract cannot be established, record exclusion.
The base is the unique first parent of the earliest eligible commit, pinned by full
40-hex SHA; merge parents other than first are excluded and ambiguity stops selection.
Future requirements: collect issue creation date and issue text after intervention,
before any linked PR, commit, discussion, outcome or test diff is revealed. Freeze
earliest five eligible independent demands per repo in chronological order; tie-break
by issue ID. Issue text must identify requirement and acceptance oracle; ambiguous,
mixed and missing authority are excluded with reasons, no outcome-based refill.
Freeze candidate SHAs, tests, manifest, exclusions and oracle hashes separately;
predict paired costs before revealing future patches. Disclosure must identify any
prior reading, accidental exposure, or selection based on outcome; label EXPOSED.
The existing httpx and previously searched repositories are development only unless
an independent audit establishes unexposed episodes; never claim true blindness from
this document alone. Stars/commit counts are eligibility proxies, not representativeness.
STOP if independent personnel, dated evidence, immutable manifests, or test suite
cannot be established. No cohort has yet been selected or validated.
