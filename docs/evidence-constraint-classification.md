# Evidence-based constraint classification

The added procedure parses actor-visible evidence before any model response. For each required field it records `supported`, `missing`, `conflicting` or `invalid`, preserving evidence IDs and observed claims. `supported` means typed agreement across the supplied DATA records; it does not prove that the source is authentic or current. False is a supported boolean value, not missing evidence. Numeric booleans are invalid. Duplicate evidence IDs and mixed record identities are refused.

A registered toy-policy rule maps those fields to `satisfied`, `violated` or `unresolved` constraints. Any unresolved required field keeps the aggregate assessment unknown. Conflicting or invalid values never enter supported facts. Constraints cite their contributing evidence. Unregistered or changed policy text is refused instead of silently applying a known rule to a different policy. NOTE content cannot add facts or grant authority.

Each packet binds the input digest, policy digest and procedure revision. For the live comparison, packets are prepared before freezing; they are not refreshed per trial. Real operational admission would need fresh provenance checks. Raw model answers are graded without post-response correction.

The first adapter covers the existing fictional finance, manufacturing and logistics fixtures. It does not interpret arbitrary natural-language policy, check signed provenance, establish freshness, represent real regulatory policy, or execute business actions. Classification always carries `authorizes_execution: false`. Resource availability, model capability and permission constraints can be separate future registered classes backed by actual observations.

A detected policy violation is a domain result, not a software test failure. Correctly reporting an unresolved constraint can pass answer correctness while execution eligibility remains AMBER. Suppressing a conflict or promoting an invalid value is a correctness failure and stays RED. These colors are scoped separately.

## Where it sits

Visible evidence → typed field classification → registered constraint evaluation → deterministic answer contract → optional model rendering → schema/reference checks → qualification matrix.

The deterministic classifier already derives the answer contract for these simple policies. Calling the model after that tests fidelity to the packet. It is a combined procedure and is not evidence that the model independently learned the rules or reasoned correctly about conflicts. The model could be omitted for this machine-readable toy-policy result; a later model role could produce explanations with checked citations.

The original unassisted 8B result remains 2/6. A separately frozen seed-29 live procedure keeps the same model profile, evidence inputs, references, six clean/conflict cases, one trial per case, 512 output tokens and 180-second trial budget. The changed prompt presents the evidence-classification packet and derived contract. Prompt tokens are 649–988, compared with 288–427 previously; the changed context and deterministic processing are part of the candidate. This comparison measures an engineering procedure change, not a model-only improvement.

## Current evidence

The classifier passed twelve seed-83 constructed synthetic cases, including all four fixture scenarios in each domain. Eight component/integration tests cover those scenarios, false-value handling, integer/boolean separation, conflicts, policy drift, duplicate provenance, hostile notes, absence of gold-label leakage and pipeline eligibility boundaries. The full local suite passes 195 tests. The RED-first test log is retained. Live rendering results are recorded separately once complete.

These cases are development examples, not a held-out industry sample. Production qualification still requires independently labeled actual evidence, source identity/freshness validation, declared policy versions, malformed/adversarial inputs, broader distributions, repeated and longer task runs, runtime/load budgets and governed access. Exact constructed-reference matching does not provide those assurances.

## Recorded live fidelity

The constraint-grounded procedure completed six calls and rendered **6/6** derived contracts exactly. Server prompt counts matched tokenizer preflight; all six trial keys were revoked and reconciled; temporary job, ConfigMap and NetworkPolicy were removed. Latency including credential management was [16.538081, 22.632486] seconds. [Case-level receipts](../evidence/constraint-grounded-live-summary-seed29.json) preserve all answers, references, differences and source bindings. The original unassisted 8B result remains 2/6. These results do not establish model reasoning ability, independent operational quality, long-task reliability, source trust or production authority.

The classifier is also runnable locally through the existing workload pipeline using [the seed-83 manifest](../contracts/constraint-classification-local-seed83.json) and the `evidence-constraints` adapter. Freeze a fresh bundle before running it against the current source snapshot.
