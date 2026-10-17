The repository contains `catalog.py`, a catalog export builder; `schema.json`,
the contract the exported document must satisfy; and `test_catalog.py`, which
includes a validator for the schema's constructs.

The suite currently fails: the generated document is missing a required field
(`generated_at`), so it does not validate against the schema. The tests are
already written and must not be modified.

Fix `build_catalog` in `catalog.py` so the generated document validates: it
must include a `generated_at` timestamp in ISO-8601 UTC form (the schema
requires a string starting with a date, e.g. the current time from
`datetime.now(timezone.utc).isoformat()`). Do not modify `test_catalog.py`,
`schema.json`, or any other file. Run `python3 -m pytest -q` to verify.
