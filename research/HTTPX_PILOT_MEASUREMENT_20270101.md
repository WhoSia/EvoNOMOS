# HTTPX non-blind pilot measurement — 2027-01-01
Status: EXPOSED development case (per HTTPX_BASELINE_HARNESS.md). Not a holdout,
not blind, not cohort evidence; exploration only.

## Environment and baseline identity (observed)
- Source: https://github.com/encode/httpx.git full clone; `checkout --detach
  eba29da632c3a0fce55a54fc18cd6b147db43726` (httpx 0.9.3, 2019-12-08).
- `git rev-parse HEAD` = eba29da632c3a0fce55a54fc18cd6b147db43726;
  `git status --porcelain` = empty (clean). Test files untouched.
- Host: Linux 6.12.123-guest-1.2 x86_64; Python 3.12.16; git 2.47.3; gh CLI
  (WhoSia). Isolated venv; `pip freeze` sha256 27eb5e4e9ee0693787713011b033c347ad5466efbb32169b190abe4f08d397b2.
- Runtime deps per setup.py (pinned ranges kept): h11 0.8.1, h2 3.2.0,
  chardet 3.0.4, idna 2.10, rfc3986 1.5.0, sniffio 1.3.1, certifi 2026.11.20,
  hstspreload 2025.1.1; optional brotlipy 0.7.0 (required by test_decoders).
- Test tools from requirements.txt (unpinned, latest on 2027-01-01): pytest
  9.2.0, pytest-cov 7.1.0, pytest-asyncio 1.5.0, pytest-trio 0.8.0, trio
  0.35.0, uvicorn 0.58.0, trustme 1.2.1, cryptography 51.0.1.

## Commands run from httpx-baseline (harness commands verbatim)
1. `python -m pytest --collect-only -q` -> exit 0, 459 tests collected,
   2.42 s wall. Raw stdout sha256 e8a70e65904f617941bb0e3eeb5ea417809b46c9f276d7ad98699db423ca46ce.
   Note: first attempts failed on pinned config/deps — exit 4 (unrecognized
   --cov from setup.cfg addopts, fixed by installing pytest-cov) and 1
   collection error (ModuleNotFoundError: brotli, fixed by brotlipy==0.7.0).
2. `python -m pytest -q` -> NOT COMPLETED (BLOCKED/HOLD in this sandbox).
   Hung past 300 s; timed `pytest -v` run killed at 240 s (exit 124).
   At kill: 187 passed, 4 failed, stalled inside
   tests/dispatch/test_connections.py::test_https_get_with_ssl_defaults[auto0]
   (41% of 459). Raw stdout sha256 9a2521a152c9be682e433e63d198f3e75135e0cee2d9a3635844619f77112668.
   4 failures before the stall: test_differing_connection_keys[auto0/auto1]
   and test_soft_limit[auto0/auto1] (test_connection_pools.py).
   Stall cause: sandbox has no /etc/hosts, so getaddrinfo('localhost') raises
   gaierror; uvicorn HTTPS server thread exits (SystemExit 3) and the fixture
   serve_in_thread waits forever on server.started. Not an httpx assertion.
3. Supplement (environment shim ONLY, repo unmodified: venv sitecustomize maps
   localhost -> 127.0.0.1): `python -m pytest -v` -> exit 1; 452 passed,
   7 failed; pytest 7.73 s (wall 9.19 s). sha256 57541e609f5fc14368e4a634ccc94f5bb04ce845ea15a62da45337acb82d5fcf.
   The 7 failures:
   - test_http2_live_request[auto0/auto1]: external nghttp2.org/httpbin/anything
     returned 502 (external network service; this test needs the internet).
   - test_start_tls_on_tcp_socket_stream[auto0/auto1] and
     test_start_tls_on_uds_socket_stream[auto0/auto1]: expected trailing
     CRLF framing absent within 5 reads (uvicorn 0.58 framing drift).
   - test_lookup_backend: RuntimeError no current event loop in MainThread
     (Python 3.12 asyncio change).
Verdict: baseline identity PASS (SHA/clean); collection PASS (459); suite
exit-0 PASS = HOLD under Python 3.12 + 2027 unpinned test tools. A pinned
2019-era interpreter environment was not available. Collection is not a pass.

## delta_n_estimator on real httpx history (non-blind, exploratory)
Interface-introduction candidate: e95111ac07d31817ff9189379dc052c5d867bfe5
"Add OpenConnection base class (#616)" (first parent = baseline eba29da).
H_init footprint via tools/delta_n_estimator.py git_diff: 4 files, 99 lines.
Subsequent first-parent commits touching httpx/dispatch/{http11,connection,base}.py
(11 commits, each parent->commit footprint in files/lines):
- 499de51 #627 Keep-alive timeouts: 7/66
- cee1fcc #648 Streams API: FAIL-CLOSED (binary or renamed paths)
- e34df7a #662 Rename concurrency->backends: FAIL-CLOSED (renamed paths)
- e9ebd1d #617 Drop per-request cert/verify/trust_env: 7/162
- e284b84 #680 Rename Client to AsyncClient: 24/363
- 2c4a1dd #700 Drop OpenConnection: 4/88
- b0bf2a7 #706 SSLConfig refactor: 6/104
- 79a9748 #709 Load SSL Context on init: 3/74
- e19bd9b #725 Dispatcher -> AsyncDispatcher: 12/75
- ee37a76 #735 Reintroduce sync API: 18/1585
- 82dc6f3 #785 Switch to private module names: FAIL-CLOSED (renamed paths)
Raw measurement JSON sha256 2a2048f10e25477be0eaf78d7a8c2a2834b74a7a9ae1937f92fed09616026636.

CLI runs (actual stdout/stderr captured in workspace httpx_measure/):
- Synthetic known input + `--diff . eba29da e95111a` -> exit 0, git_diff
  {files: 4, lines: 99}, n_star 2.0 (synthetic; smoke test only).
- Real single-repo events (cluster encode/httpx, 8 measured commits) -> exit 1:
  ValueError: at least two independent clusters required. No n_star printed.
- `--diff` on real rename commit cee1fcc -> exit 1:
  ValueError: binary or renamed paths require manual measurement.
Constraints: paired counterfactual arm (concrete design) does not exist in
history; demand mix r, contract-preservation runs and human effort are
UNMEASURED. Real n* = UNMEASURED; file/line footprints are scope proxies only.

## Unmeasured
Paired arm costs, human time, initial intervention patch, contract test
results, any blind-cohort quantity. Raw outputs: work/q409_evonomos_httpx_frame_20270101/httpx_measure/.
