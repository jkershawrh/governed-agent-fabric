# Evaluation card v1

A derived, checkable reporting artifact for completed qualification runs. The card states what was measured, under which construct, with which reliability statistics, and what the evidence does not establish. It is produced by `evaluation_card.py` from a frozen bundle plus report (workload-pipeline mode) or from a portable document-pilot freeze plus issuer-signed packet (portable-pilot mode). Cards are derived, never hand-authored: the `check-*` commands recompute the card from the underlying run and refuse any mismatch.

The reporting discipline follows emerging agent-evaluation practice: a construct statement with a gaming analysis before any metric, pass∧k (success on every run) separated from pass@k (success at least once), Wilson intervals on small cohorts, disclosed grading basis and holdout policy, and LIVE/REHEARSAL/OFFLINE evidence labels (Chen et al., *Emerging Trends in AI Agent Evaluation*, Oct 2026, sections 1a, 1c, 1d, 1f, 1h, 3g).

## Emit and check

From a workload-pipeline run (the offline README example):

```sh
.venv/bin/python evaluation_card.py emit-pipeline \
  --bundle runs/evalcard-smoke-frozen.json \
  --report runs/evalcard-smoke/report.json \
  --construct contracts/operational-triage-construct-v1.json \
  --output runs/evalcard-smoke/evaluation-card.json
.venv/bin/python evaluation_card.py check-pipeline \
  --card runs/evalcard-smoke/evaluation-card.json \
  --bundle runs/evalcard-smoke-frozen.json \
  --report runs/evalcard-smoke/report.json \
  --construct contracts/operational-triage-construct-v1.json
```

From a portable document-pilot run directory (`freeze.json`, `packet.json`, `public-key.json`, optional `baseline.json`):

```sh
.venv/bin/python evaluation_card.py emit-pilot \
  --run-dir runs/portable-pilot-run \
  --construct contracts/document-intake-construct-v1.json \
  --output runs/portable-pilot-run/evaluation-card.json
.venv/bin/python evaluation_card.py check-pilot \
  --card runs/portable-pilot-run/evaluation-card.json \
  --run-dir runs/portable-pilot-run \
  --construct contracts/document-intake-construct-v1.json
```

A construct sidecar is mandatory: a substantive `statement`, `metric` and `gaming_analysis` (how a system could satisfy the metric without the capability). `contracts/operational-triage-construct-v1.json` covers the seed suite and `contracts/document-intake-construct-v1.json` the document-intake pilot. Pairing a construct with the wrong workload is not machine-checked in v1; the card records `construct_sha256` so a mispairing is detectable later.

## What the card reports

Per system (one workload × candidate cell):

- `scaffold` (adapter, procedure revision) kept separate from `model_binding` (candidate kind, profile digest), so model and scaffold effects are not conflated.
- `repetition`: trials per case, case count, total trials, incomplete trials.
- `single_attempt_rate` (trial-level success), `pass_at_k` (cases with at least one success) and `pass_all_k` (cases with every run successful), each with a Wilson 95% interval.
- `reliability_claimable` with the reason it is or is not.
- `performance`: latency mean and max over completed trials, model calls, deadline.
- `evidence_label`: LIVE (live adapters), REHEARSAL (retained-response replay), OFFLINE (deterministic), MIXED.
- Optional `gates`, `color` and `scope` carried from the run, and the pilot's deterministic `baseline_comparison`.

Card level: `construct`, `evaluation` binding digests (plan/freeze and report/receipt), `uncertainty` (method, grading basis, judge-error disclosure), `holdout_policy`, `verdict` (`authorizes_execution` always false) and `limits` inherited from the run.

## Rules the card enforces

- No construct, no card: thin or missing statements, metrics or gaming analyses are refused.
- k = 1 cannot claim reliability: `pass_at_k` is never reported as evidence of consistency.
- Incomplete trials (deadline or adapter failures) block reliability claims for that cell.
- Where grading relied on model review, the card says so and states that intervals understate total uncertainty because judge error is not quantified.
- In pilot mode the packet's issuer signature and receipt digest are verified, and the receipt must match the frozen protocol and profile.

## Limits

- Wilson intervals describe sampling uncertainty of the measured case set only. Judge error, reference-authoring error and generalization to new tasks are outside them.
- The card adds no claims beyond the run: retained RED results remain RED, and small cohorts produce wide intervals, which is the honest report.
- `card_sha256` (digest of the card body) supports later notarization, for example into the are-immutable-ledger, but the card itself is unsigned in pipeline mode. Pilot mode verifies the measured record's signature; the issuer remains responsible for truth.
- No card grants execution authority, production eligibility or fleet capacity.

## Wiring status

- `value-evidence-framework` consumption exists on its `codex/evaluation-card-v1` branch (unmerged): `vef evalcard <card> --uri <uri>` validates the card against a pinned schema copy and derives a structured evidence source. A RED verdict derives `rejected`/`unverified`; a LIVE card with claimable pass-all-k for every system derives `candidate` at `medium` at most. Cards cannot make a claim `accepted`.
- `are-immutable-ledger` notarization exists on its `codex/evaluation-card-v1` branch (unmerged): `adapters/evalcard/evalcard_to_ledger.py notarize` chains the card bytes with the card digest as both idempotency key and input hash, and `verify` checks the proof receipt against the ledger.
- The platform is deployed on infra01 (`eval-cards` namespace): the ledger and an MCP server exposing validate, summarize, notarize, verify and chain-query tools over `https://mcp-eval-cards.apps.ocpv-infra01.dal12.infra.demo.redhat.com/mcp` (bearer token in the `eval-cards-tokens` secret). The canonical standard, validator, MCP server source and deployment live in the `eval-cards` repository. See its `docs/` for architecture, event flow, use cases and the white paper.
- Display in Launchpad or platform-dashboard remains unwired.
