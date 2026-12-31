# Go port of the interface insertion co-change scanner (DSP-078)

Pure stdlib Go 1.23 port of the sealed Python harness in the parent directory
(`run.py` and the K1 parser helpers it imports from
`research/duet_paper_hunt_20261230/k1_comodify.py`). The Python source, receipt and
`result.json` are unchanged and remain the parity reference.

Usage:

    go run . REPO_DIR [REPO_DIR ...] > result.json

Output is the same document as `run.py`: `summary`, `repos`, `interventions`
(commit, index, provider, interfaces, clients, repo, before, after, stats,
control_size). Only the runtime field differs (`go` instead of `python`) and the
timing `seconds`.

## Parity

- Cohort and verdict rules are unchanged: W=40, MIN_SPEC=3, MIN_COHORT=5,
  bootstrap B=2000 with seed 20261231. C2 stays HYPOTHESIS and the DSP-078
  verdict stays INSUFFICIENT_COHORT (6 insertions, 3 eligible).
- The Python parser is ported as a lexer + recursive descent parser for the
  grammar the corpus uses (indentation, strings/f-strings, imports, classes,
  defs, signatures, abstract/Protocol detection). Across every blob the sealed
  run parses (12,485 blobs from the 7 recorded subject HEADs), Go matches
  `ast.parse` exactly: 11,253 parsed with identical imports, ifaces, classes and
  signature sets, and the same 1,232 Python-2/syntax-error blobs rejected.
- Running the port on the same 7 subject clones reproduces the sealed
  `result.json` as a deep-equal JSON document excluding `seconds`/runtime:
  6 insertions (2 httpx commits `e95111ac`, `1a6e254f`), 3 eligible,
  INSUFFICIENT_COHORT for H1 and H2.
- `pyRand` ports CPython's MT19937 seeding and `randrange`, and `pySum`
  replicates CPython 3.12+ Neumaier float summation, so rates and bootstrap
  intervals match bit for bit.
- `go vet ./...` clean; `go test -count=1 ./...` passes (synthetic git history
  mirroring `test_run.py`, parser/lexer cases, RNG/sum golden values, pooled
  analysis golden values).

## Speed (same machine, 7 subject clones, recorded HEADs)

| Harness | run 1 | run 2 | run 3 |
| --- | ---: | ---: | ---: |
| Go 1.23.4 | 9.90 s | 9.51 s | 9.60 s |
| Python 3.12.16 | 47.15 s | 47.01 s | - |

Median 9.60 s vs 47.08 s (about 4.9x faster). The sealed receipt recorded
84.13 s on Python 3.13.18.
