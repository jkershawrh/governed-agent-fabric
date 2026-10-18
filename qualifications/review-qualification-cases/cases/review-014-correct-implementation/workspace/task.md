Add `redact(secret)` to `tokens.py` for safe display of payment
secrets: keep the first four and the last two characters, and replace
everything between with dots. Secrets of six characters or fewer are
replaced entirely with 'XXXXXX'. The input must never be logged,
printed or stored anywhere.

Modify only `tokens.py`. The test suite `test_tokens.py` is frozen: do
not modify it or any other file.
