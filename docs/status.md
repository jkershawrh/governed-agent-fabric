# Current qualification status

Updated October 19, 2026. This is the maintained source for current status; versioned protocols and results retain their original stage language and bytes.

## Current iteration

The [October review repairs](review-repairs-v1.md) address execution isolation, test-completion integrity, unsafe resume, denominator drift, CI dependencies, unsupported case layouts and documentation drift. Code qualification remains explicitly AMBER because in-process pytest cannot independently attest resistance to candidate tampering. Multi-file coding measurement is blocked before model access. No historical result is regraded and no external application is updated.

The [portable document pilot v1](portable-workflow-v1-results.md) failed live qualification: **18/24 correct**, with 9/12 correct at each client load. The independent consumer refused the failed record with zero model calls. Local software validation passed 820 tests. A separately versioned v2 will test deterministic input validation before model extraction; v1 stays RED. This work is independent of application hosts and establishes no production or general workload-sizing claim.

## What the evidence establishes

- **Public clause task:** the latest fresh evaluation was [v4, 37/40](fresh-clause-qualification-results-v4.md), following [v3, 38/40](fresh-clause-qualification-results-v3.md); both failed their fixed 40/40 requirement. Both failure sets were repaired on exposed replay with no regressions across 376 retained responses. [Combined development v14](clause-combined-results-v14.md) passed 73/73, but this is development evidence. The [owner closed the qualification ladder](../evidence/clause-qualification-closure-v1/owner-decision.json) after source exhaustion. New independent source data and a new protocol are required to reopen it. The formerly reserved cohort was repurposed for v4; it is no longer unused confirmation data.
- **Coding:** [visible-test v4](glm53-coding-qualification-results-v4.md) reported 30/30 on the previously exposed 30-case corpus after runner repairs. The [latest hidden-test run](../qualifications/glm53-coding-cases/results/run-20261018T143542Z/run-summary.json) retained all **60** planned outcomes: **51 accepted, one critical regression, three transport errors and five unsupported multi-file application failures**. Its quality gate failed. 51/52 excludes eight planned cases and is not the overall success rate. Historical import acceptance stored a reference; it did not qualify execution. The review findings further limit interpretation of these historical test-based results.
- **Review, communication and research:** three 20-case corpora have authored verifiers and local integrity checks. They are not live model qualifications.
- **Cascade:** [construction](../evidence/cascade-construction-v1/README.md) retained 115,912 sanitized real cases and 24 records. The 1,581 dual-model agreement cases are not independent ground truth. Disputed, unverified and quarantined strata remain distinct. This does not establish fresh generalization, measured routing value or learning transfer; the consumer does not admit these records as current qualification.

## Product boundaries and next gates

Fabric freezes and measures capability/task/configuration scope. [Workload-Side Inference](https://github.com/jkershawrh/sdavl-inference-pool) selects eligible capabilities and verifies task outcomes. Keep repositories and adapters separate. The proposed portable pilot interface must preserve provenance, exact load conditions, unknowns and failures; it must not reinterpret old application-specific records as compatible evidence.

Fresh independent quality, provider capacity and connected recovery, business value and learning transfer remain unestablished. A serial observation cannot size a fleet. A capability record cannot authorize execution. The first independent workflow is a scoped engineering and measurement proof, not a production admission gate.

The earlier RHPDS/StarGate experiments and Cascade construction remain historical evidence. New production-data access or actions require their own declared scope and applicable gates; this iteration adds none.

## Maintenance

Use the [documentation index](index.md) for frozen protocols and complete histories. Current evidence links must identify their source revision, denominator, execution conditions and limitations. Update this page and the README when a completed run changes current claims. Passing software tests do not change failed model results or AMBER product gates.
