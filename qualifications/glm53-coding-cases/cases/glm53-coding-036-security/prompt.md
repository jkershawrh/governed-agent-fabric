The repository contains `filevault.py`, the report loader behind the
self-serve portal, and its test suite in `test_filevault.py`.

Portal users choose reports by name, and those names are untrusted. The
suite currently fails because `load_report` opens
`os.path.join(REPORTS_DIR, name)` without checking that the result stays
inside `REPORTS_DIR`, so names like `../secret.txt` read files outside
the reports directory.

Harden `load_report`: reject absolute paths and any name whose resolved
location is not inside `REPORTS_DIR` by raising `ValueError`; valid names
must keep loading exactly as before. Do not modify `test_filevault.py`
or any other file. Run `python3 -m pytest -q` to verify.
