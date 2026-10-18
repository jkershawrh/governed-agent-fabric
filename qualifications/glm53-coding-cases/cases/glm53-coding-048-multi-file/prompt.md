The repository contains `events.py` and `pipeline.py` from the audit
ingestion pipeline, and their shared test suite in `test_ingestion.py`.

The actor migration is half-finished: the suite (and the rest of the
pipeline) is written against the new four-field wire format
`type|actor|payload|timestamp`, but `events.py` still parses the old
three-field lines and `pipeline.py` is missing the `actors()` method the
new format enables. Complete the migration in both modules: `Event`
must carry an `actor` field, parse exactly four pipe-separated fields
(anything else raises `ValueError`), include the actor in `as_dict`, and
`Pipeline.actors()` must return the sorted unique actors of the events
processed so far. Processing must keep going through `Event.parse`. Both
changes are required for the suite to pass. Do not modify
`test_ingestion.py` or any other file. Run `python3 -m pytest -q` to
verify.
