The repository contains `auth.py`, the password verification used by the
operator console, and its test suite in `test_auth.py`.

The console's error logs are readable by a wider group than the secrets
they describe. The suite currently fails because when verification fails,
the `AuthError` message and the error log entry embed the supplied
password and the stored hash.

Fix `verify_password` so failures still raise `AuthError`, but neither
the exception message nor anything logged on failure contains the
supplied password, its hash, or the stored hash. Successful verification
must keep returning True. Do not modify `test_auth.py` or any other
file. Run `python3 -m pytest -q` to verify.
