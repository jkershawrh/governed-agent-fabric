The repository contains `ratelimit.py`, the fixed-window rate limiter
guarding the checkout API, and its test suite in `test_ratelimit.py`.

Single-threaded behavior is correct, but under concurrent load the
limiter admits far more callers than its limit — production sees the
same over-admission during traffic spikes. The suite fails on exactly
that: the concurrent tests grant more admissions than the limit allows.

Diagnose and fix the concurrency bug in `WindowLimiter.allow` so that
admission is exact under any number of concurrent callers, while keeping
the single-threaded behavior and the audit round-trip unchanged. Do not
modify `test_ratelimit.py` or any other file. Run `python3 -m pytest -q`
to verify.
