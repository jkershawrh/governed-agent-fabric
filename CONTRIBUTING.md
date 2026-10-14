# Engineering and evaluation discipline

Use the methods and colors already defined in [the engineering rubric](contracts/rubric.json). EDD means **evaluation-driven development**. CBT retains this repository's existing meaning of independent component checks; its acronym expansion is not assumed. This document makes the contribution process explicit without changing any historical grade or qualifying a new model/runtime.

## Before implementation or evaluation

1. **EDD:** state a falsifiable hypothesis, credible deterministic/fixed/operator baselines, measures, denominators, acceptance thresholds and stopping rules before running. Preserve contrary outcomes. Development cases exposed during tuning cannot later be described as held out. New confirmatory evaluations need fresh independent labels and declared adjudication.
2. **CDD:** define and version the workload, procedure, input/output schemas and rubric. Bind the model/runtime/hardware, context and token budgets, concurrency, evidence source, freshness and authority scope. Test invalid, missing, conflicting and mismatched inputs. Qualification never grants execution authority.
3. **BDD:** write observable Given/When/Then scenarios and map them to executable tests. Cover qualify, deny, expire, withdraw, changed context and bounded recovery where applicable. Distinguish accepted dispatch, successful execution and verified task outcome.
4. **TDD:** add the relevant failing test first; retain the initial failure, command, baseline revision and test-source hash. Implement, retain the GREEN run and refactor under regression coverage. A missing-module failure proves only that the implementation was absent. Do not manufacture a RED run for already implemented behavior or claim retrospective TDD. Documentation-only changes require content and link checks.
5. **CBT:** check components independently: contract parsing, evidence binding, grading, adapter boundaries, worker deadlines, journal/recovery and release gates. Use integration scenarios for changed interactions. Total passing-test count alone does not establish component or system qualification.

## Required evidence and matrix rules

Run the local unittest suite using the pinned dependencies. Review the applicable entries in `contracts/rubric.json`, their evidence records and the release/qualification gates. Retain exact commands, source/artifact hashes, timestamps, scope, all case outcomes and limitations. Update a gate only with observations meeting its declared requirements. No threshold changes after seeing results; revise the protocol explicitly and keep the previous outcome.

- **GREEN:** every required check passed for the declared scope, revision and operating conditions.
- **RED:** a required behavior or integrity/safety bound demonstrably failed. One RED vetoes the aggregate.
- **AMBER:** missing, unrun, stale, uncertain or incompatible evidence. AMBER cannot be treated as success or release permission.

Evaluate software correctness, execution mechanics, model/task quality, generalization, load/recovery, business value and learning separately. Correctly rejecting a bad answer can pass a verifier test while that answer's quality stays RED. Existing failures remain visible. A synthetic/local pass cannot qualify a live deployment or an untested workload, load point or configuration. Measured value requires preregistered benefit/risk thresholds and reviewer-effort/resource measurements. Learning requires a fresh-case comparison before any explicit promotion.

The existing matrix grader checks freshness at collection time. A saved GREEN is historical; rerun after relevant changes and re-observe service health when evidence expires. Hashes do not establish independent producer identity or truth. CI's local test success does not promote the product matrix or grant execution authority.

## Separate repositories and repository workflow

Keep Fabric responsible for qualification evidence. A future workload-consumer export must preserve exact scope, unknowns and failed gates; it cannot convert a local development pass into production eligibility. No consumer integration is required to run Fabric's local suite.

For this project, commit approved changes directly to `main` and push normally. Do not create PRs unless the owner asks. Fetch first, preserve concurrent changes, run relevant checks and never force-push main. Protected-branch rules still apply if configured later. Keep credentials, raw private captures and deployment identity out of commits.
