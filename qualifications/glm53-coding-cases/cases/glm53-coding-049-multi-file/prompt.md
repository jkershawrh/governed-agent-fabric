The repository contains `config.py` and `service.py` from the report
service, and their shared test suite in `test_settings.py`.

The service needs typed settings access, and the two modules must change
together: add `get_int(settings, key, default)` and
`get_str(settings, key, default)` to `config.py` — the value for `key`
is returned when present and of the right type, the default when the key
is missing, and `ConfigError` when the value has the wrong type — and
update `service.py` so `build` reads `port`/`workers` through `get_int`
and `header` reads `name` through `get_str` (a wrongly-typed setting
must surface as `ConfigError` from the service, not a silent string in
the output). Both changes are required for the suite to pass. Do not
modify `test_settings.py` or any other file. Run `python3 -m pytest -q`
to verify.
