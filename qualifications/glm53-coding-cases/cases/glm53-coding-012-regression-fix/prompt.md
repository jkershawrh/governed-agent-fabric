The repository contains `slugs.py`, the slug generator used by the
content pipeline, and its test suite in `test_slugs.py`.

The suite currently fails: `slugify` maps every non-alphanumeric character
to a hyphen but never cleans up, so padded or punctuated titles produce
leading, trailing and repeated hyphens ("  Great Work!  " becomes
"-great-work-"). The regression tests pinning the cleaned form are already
written and must not be modified.

Fix `slugify` in `slugs.py` so that the full test suite passes: the result
must never start or end with a hyphen and must never contain consecutive
hyphens, while simple titles keep slugging exactly as before. Do not
modify `test_slugs.py` or any other file. Run `python3 -m pytest -q` to
verify.
