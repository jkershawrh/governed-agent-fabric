The repository contains `textutil.py`, a text helper module used by the
reporting pipeline, and its test suite in `test_textutil.py`.

The suite currently fails: `wrap` is not implemented. The tests for it are
already written and must not be modified.

Implement `wrap(text, width)` in `textutil.py` so that the full test suite
passes. It must break text into lines of at most `width` characters without
splitting words, preserve the word order (joining the lines with single
spaces reproduces the input), and raise `ValueError` when `width` is less
than 1, matching the existing tests exactly. Do not modify
`test_textutil.py` or any other file. Run `python3 -m pytest -q` to verify.
