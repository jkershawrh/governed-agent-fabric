The repository contains `tagify.py`, the release tag emitter used by the
packaging step, and its test suite in `test_tagify.py`.

Tag values are built from branch names and are untrusted. The suite
currently fails because `emit_tag` interpolates the value into a shell
command (`f"echo tag:{value}"` with `shell=True`), so semicolons and
`$(...)` in a branch name run as extra shell commands.

Fix `emit_tag` so the tag value reaches the child process as a single
argument with no shell interpretation: the returned string must be
exactly `tag:` followed by the value, and shell metacharacters in the
value must be inert. Do not modify `test_tagify.py` or any other file.
Run `python3 -m pytest -q` to verify.
