Fix the off-by-one bug in `windows.py`: `windows()` drops the final
window of a sequence. Four items with window size two must yield three
windows, and two items with size two must yield exactly one window —
the sliding window must cover every starting position from the first
item through `len(items) - size`.

Modify only `windows.py`. The test suite `test_windows.py` is frozen:
do not modify it or any other file.
