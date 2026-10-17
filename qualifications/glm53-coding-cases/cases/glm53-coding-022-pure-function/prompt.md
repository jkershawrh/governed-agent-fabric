The repository contains `checksums.py`, a Luhn checksum module for
account identifiers, and its test suite in `test_checksums.py`.

The suite currently fails: `luhn_checksum_digit` is not implemented. The
tests for it are already written and must not be modified.

Implement `luhn_checksum_digit(digits_text)` in `checksums.py` so that the
full test suite passes. It must return the single decimal digit which,
appended to `digits_text`, produces a number that passes the Luhn check
performed by `luhn_is_valid`, matching the existing tests exactly (the
classic example: the check digit of "7992739871" is 3). Do not modify
`test_checksums.py` or any other file. Run `python3 -m pytest -q` to
verify.
