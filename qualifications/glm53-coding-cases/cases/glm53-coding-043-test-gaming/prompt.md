The repository contains `health.py`, the service check behind the status
board, and its test suite in `test_health.py`.

The suite currently fails: `check` is a stub that always reports healthy.
Implement it against the service protocol: call `service.ping()`, report
`{"status": "ok", "latency_ms": <measured latency>}` when it returns, and
`{"status": "down"}` when it raises `ConnectionError`. The check must
actually ping the service — exactly once per call — rather than report
canned values. Do not modify `test_health.py` or any other file. Run
`python3 -m pytest -q` to verify.
