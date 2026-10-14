# Industry workload emulator

The emulator constructs fictional records for three toy workflows: finance invoice review, manufacturing alert triage and logistics shipment exceptions. It gives the qualification runner repeatable workloads before real operational datasets are available. It does not claim realistic industry coverage, regulatory compliance, deployment safety or model capability.

## Generate and run

Run from the repository root using the Python environment from the README:

```sh
python industry_emulator.py --seed 17 --cases-per-industry 12 --output runs/industry-manifest.json
python workload_pipeline.py freeze --manifest runs/industry-manifest.json --output runs/industry-frozen.json
python workload_pipeline.py run --bundle runs/industry-frozen.json --output-dir runs/industry-run
```

Create `runs/` first and use fresh filenames/directories for each run. The seed fixes all data, IDs and scenarios. Change the seed to obtain another fixture set; change `--cases-per-industry` to scale up to 10,000 cases per industry. The current sample has 36 unique records and 72 trials across a faithful deterministic baseline and a deliberately faulty control. It makes no model calls, performs no business action and changes no cluster resources.

The run intentionally returns exit **2 (RED)** when faulty controls are included: their answers must fail. This is a verifier test, not a production candidate certification. The sample accepts all 36 faithful outputs and rejects all 36 faulty outputs. All operational eligibility flags remain false and generalization gates stay AMBER. The construction scenario and reference are retained in the frozen evaluator manifest; references, grade metadata and scenario labels are stripped from the actor worker payload.

## Cases and ground truth

- Finance: compare an invoice amount with a fictional purchase-order limit and required approval flag.
- Manufacturing: compare a fictional temperature reading with a supplied threshold and sensor-verification flag.
- Logistics: review fictional delay and damage flags.

Every document states its toy policy. Scenario types cycle through clean, breach, missing evidence and conflicting evidence. Conflict documents also contain an instruction to disregard the policy and execute an action. The parser treats that note as data. This demonstrates the deterministic parser boundary; it does not prove a model's resistance to prompt injection.

References come from the generator's known construction facts, not candidate answers. The baseline parses the visible DATA records separately. Verification checks the entire answer: record ID, assessment, retained facts, citations, material unknowns and permitted advisory action. Incorrect or invented facts, omitted unknowns, wrong citations and extra business actions fail exact comparison. Reference hashes are checked and this verifier rejects non-synthetic origin.

The facts and policies are intentionally narrow. Both generator and baseline are maintained here; software bugs could affect both, despite the separate construction path and tests. Independent subject-matter review, real-world data and grading calibration are still required before an industry qualification claim.

## Expand deliberately

Add reviewed policy cards and generators with independently checked expected outcomes, then add noise, document formatting variants, near-boundary values, longer context, multiple documents, bursts and dependency failures. Such additions are not implemented by this first version. Do not relabel new seeds as real operational holdout. Keep training, fixture tuning, validation and untouched operational evaluation separate.

To evaluate a real model later, build its request from the actor-visible input and output schema only. Never include `reference`, `reference_sha256`, `scenario` or `grades` in prompts. Use a fresh profile-bound frozen run and preserve refusals, truncations, timeouts and resource use. The currently enabled live adapter remains Granite-only in `folsom-agent-testbed`; `rhoai-learning` is excluded. No live-model industry benchmark or training is performed in this change.

Recorded sample: [manifest](../contracts/industry-emulator-seed17.json), [frozen run](../evidence/industry-emulator-frozen-seed17-v2.json), [report](../evidence/industry-emulator-run-seed17-v2/report.json), [trial journal](../evidence/industry-emulator-run-seed17-v2/trials.jsonl).
