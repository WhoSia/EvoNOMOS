# Replay (Python 3.13; python-dateutil 2.9.0.post0)

Run in this directory, with normal assertions enabled. `paths.py` and `exposure.py` need the generated JSON inputs; they are not shipped in Git.

```sh
python run.py > results.json
python history.py > history_results.json
python paths.py > path_results.json
python diagnostic.py > diagnostic_results.json
python rival.py > rival_results.json
python exposure.py > exposure_results.json
```

The full archived results and exact source hashes are identified in `receipt.json`. The experiment is an authored finite grammar, not independent demand or measured workload.
