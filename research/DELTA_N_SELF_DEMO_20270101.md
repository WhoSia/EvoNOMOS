# Delta_n synthetic CLI demonstration

Generated fixtures, not observed maintenance data. H=3; 10 synthetic clusters,
each with one S and one K; seed=1, 2000 cluster resamples. Fixed H; no
real-world coverage or independence established. Command per scenario:
`python tools/delta_n_estimator.py INPUT --seed 1 --bootstrap 2000`.

## positive — exit 0
```
{
  "r": 0.5,
  "a": 4.0,
  "b": 1.0,
  "g": 1.5,
  "n_star": 2.0,
  "h": 3,
  "g_ci": [
    1.5,
    1.5
  ],
  "bootstrap_valid": 2000,
  "bootstrap_total": 2000,
  "ci_method": "percentile cluster bootstrap; conditional on supplied data",
  "n_star_ci": [
    2.0,
    2.0
  ],
  "warning": null
}
```

## negative — exit 0
```
{
  "r": 0.5,
  "a": -1.0,
  "b": 1.0,
  "g": -1.0,
  "n_star": null,
  "h": 3,
  "g_ci": [
    -1.0,
    -1.0
  ],
  "bootstrap_valid": 2000,
  "bootstrap_total": 2000,
  "ci_method": "percentile cluster bootstrap; conditional on supplied data",
  "n_star_ci": null,
  "warning": "unbounded/undefined break-even uncertainty"
}
```

## nonadditive — exit 1
```
(empty stdout)
```
stderr final line: `ValueError: nonadditive data require sequence-level model`
CI unavailable: explicitly rejected nonadditive data.
