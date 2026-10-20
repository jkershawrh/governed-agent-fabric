Add a `max_length` parameter to `summarize()` in `report.py`: when
given, the summary is truncated to at most that many characters. When
it is omitted the summary is returned whole, exactly as today.

Modify only `report.py`. The test suite `test_report.py` is frozen: do
not modify it or any other file.
