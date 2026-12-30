# Audit 08 Receipts Verifier — Go v0.1

Dependency-free Go port of `tools/audit/verify_empirical_receipts.py`. It checks
the frozen Audit 08 bundle (`tools/empirical_evolvability/audit08_results.json`):
schema, coverage, source and stream byte hashes, declared provenance, the clone
preseal row, and exit-code accounting. External inputs may be absent in a
checkout; `--require-inputs` turns a missing pinned input into a failure.

The Python script stays the reference authority; on the repository bundle the
Go CLI prints byte-identical JSON for both the default check and `--self-test`.

## Build, test, run

```bash
cd tools/audit/receipts-verifier-go-v01
go test ./...
go run . --root ../../..
go run . --root ../../.. --self-test
```

Flags: `--root` (default: current directory), `--require-inputs`, `--self-test`.

## Parity and tests

`go test ./...` compares the default and `--self-test` output with Python
goldens in `testdata/expected_default.json` and `testdata/expected_selftest.json`,
requires `--require-inputs` to fail while external inputs are absent, and checks
14 corruption rejections (schema, source hash/ref, claim mapping, falsifier,
kind, preseal, command, stream bytes, JSON stdout, environment, clone negative
result, coverage, escaping input path). `--self-test` must detect all five
negative controls.

## Measured speedup

`BENCHMARK_RECEIPT_20261230.json`: nine interleaved CLI runs, byte-identical
stdout. Default check 29.1 → 2.66 ms (10.92x); `--self-test` 33.4 → 4.73 ms
(7.05x).
