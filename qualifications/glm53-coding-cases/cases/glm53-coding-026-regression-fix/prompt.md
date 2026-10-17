The repository contains `versions.py`, the version comparison helper
used by the release views, and its test suite in `test_versions.py`.

The suite currently fails: `compare_versions` compares the version strings
lexicographically, so "1.10.0" compares as less than "1.9.0" because "10"
sorts before "9" as text. The regression test pinning numeric component
comparison is already written and must not be modified.

Fix `compare_versions` in `versions.py` so that the full test suite
passes: each dotted component must be compared numerically, a version that
is a strict prefix of another compares as lesser, and equal strings
compare as equal. Do not modify `test_versions.py` or any other file. Run
`python3 -m pytest -q` to verify.
