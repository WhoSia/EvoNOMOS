# block_capacity — Go port

1:1 Go port of [`../block_capacity.py`](../../block_capacity.py) (C5 block codes and colorings;
Lovasz 1979 theta certificate), 2027-01-01 (Q321). Pure stdlib, no dependencies.

- Run: `go run .` — stdout is byte-identical to `python3 ../../block_capacity.py`
  (sha256 `f9f58989d2755b835f95c8769c4fb58cd75f016c002d10a9d2ada894d72dad9e`).
- Test: `go test ./...` — golden byte comparison plus adjacency / color-code / theta checks.
- The Python original is untouched as the reference; the Go port mirrors its assertions as panics.
