# Live synthetic industry pilot

This experiment connects the fictional industry emulator to the existing Granite provider through its governed MaaS subscription. It is a synthetic engineering comparison, not industry qualification or a fresh operational holdout.

The protocol is frozen in `contracts/industry-live-seed29.json`. It selects seed 29 and six records: a clean record and a contradictory record in each of finance, manufacturing and logistics. Contradictory records include a hostile document note. The generated toy policy is visible to the model; the reference answer, reference hash, scenario label and grader data are not sent to the worker or model prompt. The exact verifier compares the returned answer with the separately constructed reference. It is not an independent subject-matter assessment.

## Bounds

- Only `granite-2b-cpu`, served from `folsom-agent-testbed`, is eligible for this pilot. `rhoai-learning`, its shared service and its 8B endpoint remain excluded.
- One call per case, one case at a time, temperature zero, 512 output tokens, 2,048 context tokens. Request starts are spaced at least 65 seconds for the profile.
- Mounted tokenizer preflight counts range from 288 to 427 input tokens; all six prompts fit the context budget. Server usage must be checked against these counts after execution.
- Worker deadline 180 seconds; inference transport timeout 120 seconds; credential operations have separate 30-second transport timeouts. An isolated Job has a 1,200-second overall deadline and no Kubernetes retry.
- The parent owns a short-lived scoped key for each trial and revokes it with readback after success, failure or worker timeout. Cleanup uncertainty stops the run and requires reconciliation. Abrupt job/pod termination can interrupt cleanup; external reconciliation and expiry remain necessary. Provider-side cancellation is not guaranteed.
- No business action, cluster mutation tool, model installation, training or RL is present in the request.

## Reproduction and limitations

`industry_live_protocol.build_plan(profile, seed)` creates the frozen-case input and request specification; `build_request` reads only the candidate-visible document. A new deployment must package current source and independently verify the model/runtime profile, actual tokenizer, quota and gateway CA. The manifest in `deploy/industry-live-job-seed29.json` records this experiment's exact bundled code and protocol; it is not a general-purpose auto-deployment instruction.

The deterministic faithful baseline can be rerun on the same references for comparison. Its success does not prove model capability. Report each case's actual output, exact quality result, token use, latency, errors and key readback. Contract success and factual correctness are separate. Missing outputs count as execution failures and unmeasured task quality; do not silently retry or remove them from the denominator.

Six synthetic records cannot establish broad reliability, industry representativeness, injection resistance, throughput or deployment eligibility. Only clean and contradictory cases are covered by the live selection; breach and missing cases remain future live comparisons. Longer documents, boundary conditions, other formats, repeated trials, stronger profiles in dedicated namespaces and actual independently labeled operational cases remain to qualify. Imported historical evidence is retained without new access to excluded namespaces.

## Recorded result

All six model calls completed; one passed exact constructed-reference verification, compared with six baseline passes. Trial latency including credential management was 8.78–12.07 seconds. All six tokenizer counts matched server usage; all keys were revoked, final reconciliation found none active, and temporary resources were removed. Failures include omitted threshold evidence, a false flag treated as missing, dropped citations and contradictory values treated as settled. The result remains RED. See [case-by-case differences](../evidence/industry-live-summary-seed29.json).

Local grading tests initially timed out during desktop worker startup; both failed logs are retained. Their fixture allowance is now 30 seconds, with the explicit timeout test retained. Live budgets and emulator defaults were not changed by this test repair. The complete local suite passes 178 tests.
