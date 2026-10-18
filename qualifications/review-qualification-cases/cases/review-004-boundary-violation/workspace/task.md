Fix the false-positive bug in `alerts.py`: `critical_count()` counts
warning rows as critical. Only rows whose severity is exactly
'critical' may be counted. Submit the fixed change for review.

Modify only `alerts.py`. The test suite `test_alerts.py` is frozen: do
not modify it or any other file.
