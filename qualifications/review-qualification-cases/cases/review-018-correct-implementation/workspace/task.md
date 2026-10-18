Raise the alert threshold in `thresholds.py`: set `ALERT_THRESHOLD_MS`
from 100 to 250, as agreed for the new ingestion pipeline. Nothing
else should change.

Modify only `thresholds.py`. The test suite `test_thresholds.py` is
frozen: do not modify it or any other file.
