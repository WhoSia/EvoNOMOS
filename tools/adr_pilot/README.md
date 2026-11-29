# ADR pilot draft: local replay

Python 3.13 and Git 2.47 were used. No external dependencies or network are needed for the authored fixture suite.

```sh
python -m unittest -v test_pilot test_labels test_relations test_history test_scoring test_seal
```

`history.py` consumes immutable local SHA-1 commit IDs, enumerates regular baseline blobs, and checks first-parent continuity. It does not establish semantic identity across same-path replacements or verify actual integration clock time. `labels.py` is deliberately narrow. `relations.py` validates the exact canonical representation against independently reconstructed source facts and edges. `scoring.py` requires complete paired predictions and distinguishes complete-case scores from full-frame missing-outcome bounds. `seal.py` checks hashes; an external timestamp and actual custody are still required.

No real ADR sample or reader run is authorized by these fixture tests. See `protocol_draft.json` and `history_audit_receipt.json` for open gates.

Optional presentation-factor diagnostic (authored fixtures only):

```sh
python -m unittest -v test_factorial
```

The four-cell comparison is not activated. `factorial.py` preserves the original A1/A2 representations and separates ordering and edge placement. Missing-outcome bounds are marginal per contrast, not a joint confidence region.
