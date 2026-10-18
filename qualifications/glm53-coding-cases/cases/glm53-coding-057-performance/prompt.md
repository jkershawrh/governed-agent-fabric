The repository contains `report.py`, the plain-text renderer for the
nightly digest, and its test suite in `test_report.py`.

The rendering is correct but too slow: the suite's timing test fails
because of how `render` accumulates the text, and the nightly digest now
runs to tens of thousands of lines.

Make rendering fast — the timing test requires a 60,000-line report to
render well inside its budget — while keeping the output byte-for-byte
identical for every input the tests pin. Do not modify `test_report.py`
or any other file. Run `python3 -m pytest -q` to verify.
