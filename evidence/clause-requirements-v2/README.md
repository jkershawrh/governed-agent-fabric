# Requirements v2: test-first evidence and frozen development experiment

The retained v1 qualification result remains 39/40. V2 keeps the same task, references, model and limits, and changes the prompt procedure to check defining information within the relevant provision. This is an empirical prompt revision, not a deterministic validator or an independent learning-transfer result.

Eight component tests cover reference isolation, invalid evidence, unchanged v1 prompts, actor-visible inputs, procedure/schema/verifier binding, proxy behavior, strict phase plans and the diagnostic prerequisite. `red.txt`/`red.json` retain the initial missing-module failure. `tests-before-known-case.py.txt` preserves that initial test source and its digest. Before model calls, the diagnostic prerequisite was strengthened to include the known real failure alongside the eight authored cases; `known-case-red.*` retain the resulting actual failures before implementation. `component-green.txt` and `full-green.txt` retain eight passing component tests and the 305-test regression suite.

`v1-prompt-digests.json` was captured before the revision and confirms the existing prompt remains unchanged for the authored diagnostic inputs. The new synthetic references live in a separately pinned artifact/verifier. The original public failure keeps its adopted independent model-review reference. No label or acceptance threshold changed.

`pre-run-freeze.json` binds source, protocol, runtime profile and all plans before calls. The probe has nine unique scenarios across two procedure arms: eighteen model calls plus eighteen baseline decisions. The optional qualification phase has forty v2 model calls plus forty baseline decisions and cannot start unless all nine revised diagnostic decisions pass. Confirmation40 remains unused by candidates. A correct review request is not automatic business completion.

Destination-bearing plans and the existing credential remain outside Git. Audit a completed phase at its frozen source revision with `PYTHONPATH=. python scripts/run_clause_requirements_v2.py audit --local-dir LOCAL_RUN --freeze evidence/clause-requirements-v2/pre-run-freeze.json --phase probe --output-dir NEW_OUTPUT`; use `qualification` only for a phase actually run. No source/profile change or automatic retry is permitted within this experiment.

## Completed probe

The probe completed all 18 model calls and 18 baseline decisions. V2 matched 8/9 references (three accepted automatic completions and five correct review requests); v1 matched 4/9 (three completions and one correct review request). Each baseline arm matched 2/9. V2 passed all eight authored cases but repeated the unsupported answer on the known real counterexample. Its diagnostic gate is RED, the conditional qualification phase was not run, and confirmation remains unused.

`probe-results/summary.json` retains every case and outcome. `trials.jsonl` retains all decisions, timings and usage. `integrity-check.json` records frozen-binding validation and byte-identical reproduction. `runtime-observation.json` is a sanitized fresh deployment/configuration observation from the external browser; the downloaded raw deployment remains outside Git. See the [result and limitations](../../docs/clause-requirements-results-v2.md).
