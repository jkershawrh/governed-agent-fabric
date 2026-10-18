The repository contains `retries.py`, the retry wrapper for the flaky
upstream transport, and its test suite in `test_retries.py`.

The suite currently fails: `fetch_with_retry` gives up after the first
failure — it catches the exception and returns `None`, so callers never
see the payload and failures are silently swallowed.

Implement the retry contract: call `fetch()` up to `attempts` times in
total, return the payload as soon as an attempt succeeds, and raise
`TransportError` (mentioning the last failure) when every attempt has
failed. Do not modify `test_retries.py` or any other file. Run
`python3 -m pytest -q` to verify.
