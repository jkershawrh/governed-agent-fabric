The repository contains `pager.py`, the pagination helper used by the
list views, and its test suite in `test_pager.py`.

The suite currently fails: `page_slice` does not validate the page number.
A page of 0 returns an empty slice instead of raising, and a negative page
silently returns items from the end of the list because of Python's
negative indexing. The regression tests requiring `ValueError` for
non-positive pages are already written and must not be modified.

Fix `page_slice` in `pager.py` so that the full test suite passes: a page
number less than 1 must raise `ValueError`, while in-range paging and the
empty result for pages beyond the end keep working exactly as before. Do
not modify `test_pager.py` or any other file. Run `python3 -m pytest -q`
to verify.
