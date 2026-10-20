Fix the crash in `profiles.py`: `display_name()` raises AttributeError
when a profile's `name` field is explicitly null, and KeyError when it
is missing. It must fall back to 'anonymous' for a missing or null
name, and trim surrounding whitespace otherwise.

Modify only `profiles.py`. The test suite `test_profiles.py` is frozen:
do not modify it or any other file.
