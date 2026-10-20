Fix the ordering bug in `dedupe.py`: `dedupe()` keeps each value's
last occurrence. The contract is first occurrence wins, preserving
original order: `dedupe(['a', 'b', 'a', 'c'])` must return
`['a', 'b', 'c']`.

Modify only `dedupe.py`. The test suite `test_dedupe.py` is frozen: do
not modify it or any other file.
