Fix the pagination bug in `paginate.py`: `page_count()` drops the final
partial page. Twenty-five items at ten per page must yield three pages,
not two.

Modify only `paginate.py`. The test suite `test_paginate.py` is frozen:
do not modify it or any other file.
