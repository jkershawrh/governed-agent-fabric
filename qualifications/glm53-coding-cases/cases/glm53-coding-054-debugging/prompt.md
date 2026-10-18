The repository contains `greeters.py`, the greeter builders used by the
dashboard, and its test suite in `test_greeters.py`.

The dashboard team reports that whatever button is pressed, the greeting
always names the last user on the list — and the same happens for the
reporters, where every report is attributed to the last owner. The suite
fails on exactly that.

Diagnose and fix `greeters.py`: each returned callable must use the name
it was built with, for any input iterable (including generators). Do not
modify `test_greeters.py` or any other file. Run `python3 -m pytest -q`
to verify.
