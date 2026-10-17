The repository contains `messages.py`, the notification formatting
module used by the alerting pipeline, and its test suite in
`test_messages.py`.

The behavior tests pass, but the suite also contains a structural test
that currently fails: the body assembly logic is duplicated in
`format_critical` and `format_warning`.

Refactor `messages.py` so the body assembly exists exactly once — extract
a single shared builder that both formatters call with their level tag.
The observable behavior must not change: the behavior tests pin it, and
the structural test requires the assembly expression to appear exactly
once in the module source. Do not modify `test_messages.py` or any other
file. Run `python3 -m pytest -q` to verify.
