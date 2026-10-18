The repository contains `directory.py`, the staff directory behind the
intranet, and its test suite in `test_directory.py`.

Lookups are correct but too slow: the suite's timing test fails because
of how `find` scans the entry list, and the intranet does thousands of
lookups against a directory of tens of thousands of entries.

Make lookups fast — the timing test requires 6,000 lookups against
30,000 entries to finish well inside its budget — while keeping the
observable behavior (`add`, `find`, `size`) exactly as the tests pin it.
Do not modify `test_directory.py` or any other file. Run
`python3 -m pytest -q` to verify.
