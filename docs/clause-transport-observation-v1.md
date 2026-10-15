# Bounded worker failure observation v1

Declared after the incomplete v9 attempt and before implementation. The retained thirty-second failure cannot identify which request failed because the parent discarded sanitized worker output. This component improves future evidence; it cannot diagnose the old failure retrospectively or authorize another model attempt.

## Contract and scenarios

Keep the existing v9 prompt, checker, success response validation and runtime budgets unchanged. A separate worker emits a strict sequence of phase receipts: preflight, catalog, completion and validation. It emits one terminal result or one terminal failure. Only category/excerpt, profile and arm enter its input; references and case metadata remain excluded. Successful results must reconstruct under the unchanged v9 verifier. The module is optional and is not installed into either frozen v8/v9 runner or the main pipeline.

Given a catalog exception, the receipt identifies catalog phase and no attempted completion. Given an exception after the completion-phase marker, delivery is indeterminate unless a response has already been received. Given a validation failure after a response, record response_received without claiming a verified completion. Given a worker timeout, crash, malformed output, missing/extra event, wrong phase order or inconsistent terminal code, retain uncertainty rather than inventing a cause or asserting that no request was sent. The parent has one invocation, a forty-second deadline and no retry. HTTP bounds remain thirty seconds and output/context bounds remain 128/4096 reported tokens.

Failure output contains only a declared phase or unknown, a fixed error category, an optional HTTP status restricted to 100–599, and a delivery state from not_attempted, indeterminate or response_received. Never include exception text, HTTP bodies, URLs, credentials, arbitrary class names or stderr. Unknown errors use a fixed generic category. A timeout may preserve a verified phase prefix as an observation, but delivery remains indeterminate because incomplete process output cannot prove absence of dispatch. Receipts are local software evidence, not provider acknowledgments or attestation.

## Test-first checks and limits

Retain actual failing tests against the old worker wrapper before implementing propagation. Cover catalog/completion timeouts, safe HTTP status handling, unknown or malicious exception messages, response validation, success equivalence, input/reference isolation, wrong status/phase/order, truncated output and subprocess deadlines. Keep all old sources and artifacts byte-identical, run the complete regression suite, and publish the exact source and test evidence. No live inference is needed for this component's tests.

The component can be used only by a separately declared and frozen future diagnostic or experiment. A successful unit test or later catalog check does not repair the incomplete v9 run, prove service health, unlock its broader gate, establish quality/scale/value/learning or grant execution authority. Do not change the timeout or enable retries to make the failed experiment appear complete.
