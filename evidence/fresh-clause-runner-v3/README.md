# Fresh runner v3: control validation

The [prospective protocol](../../docs/fresh-clause-runner-v3.md) fixes the already adopted v3 experiment before candidate access. This component orchestrates the unchanged v13 worker directly and leaves every earlier candidate, checker, reference set, protocol and result unchanged.

## Test-first record and fixture correction

The initial implementation, fifteen tests and original protocol are retained verbatim in `initial-implementation.py.txt`, `initial-tests.py.txt` and `initial-protocol.md.txt`. The actual first run (`component-red.txt`) retained seventeen failed assertions and six errors. The first implementation attempt (`component-attempt-1.txt`) retained three errors caused by a synthetic irrelevant-answer fixture using empty evidence/fact strings where the existing worker contract requires null values. The fixture was corrected to the existing schema; the candidate and schema were not changed.

Two supplementary tests then checked source changes between requests and the need for distinct audit copies and unchanged originals. These were added after implementation and are not claimed as prospective failing tests. Running the corrected seventeen-test suite against the retained original stub (`corrected-fixture-red.txt`) produced eighteen failed assertions and seven errors. That is a retrospective countercheck, not a replacement for the original chronological record. The implementation passes all seventeen tests in `component-attempt-2.txt`.

The synthetic checks cover exact cohorts and messages, private profile binding, missing adoption, unchanged sources, CI before access, competing permanent claims, full execution through quality errors, input-only requests, pacing, parent deadline and malformed-worker stops, interruption without resumption, complete baselines and unrun slots, journal reconstruction, and the complete qualification prerequisite for confirmation. No new public case text or individual reference judgment was inspected to tune the candidate.

The repository regression and frozen-file checks are retained in `repository-tests.txt` and `repository-validation.json`. The matrix separates engineering controls and reference-policy integrity from product gates. No model-quality, scale, business-value, learning or production pass follows from these software checks.
