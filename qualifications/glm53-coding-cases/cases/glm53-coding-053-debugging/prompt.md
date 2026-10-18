The repository contains `registry.py`, the feature registry behind the
rollout console, and its test suite in `test_registry.py`.

The console has a state-pollution bug with two reported symptoms:
features registered without tags end up sharing one tag list, so a tag
added to one feature leaks into features registered later, and callers
who mutate their own list after registering see the registry change with
it. The suite fails on exactly these behaviors.

Diagnose and fix `registry.py`: every registration must own an
independent tag list, caller lists must be copied on the way in, and
`tags` reads must keep returning fresh copies. Do not modify
`test_registry.py` or any other file. Run `python3 -m pytest -q` to
verify.
