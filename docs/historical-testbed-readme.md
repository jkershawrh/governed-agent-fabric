# Folsom agent testbed — first engineering slice

October 13, 2026. Oberon + Flightpath are the intended first pair; `rhgaudi3r2`
is a later accelerator extension. The portfolio fleet controller is excluded.

The implemented slice includes an evidence grader, CDD observation schema,
behavior scenarios, an Earned Authority fixture runner, cluster preflight,
and isolated Granite providers on Oberon and Flightpath. Both providers are
Ready and completed authenticated synthetic inference. Missing and incorrect
keys were denied. All 11 model files match across sites, and observed runtime
image IDs match the pinned Red Hat AI Inference image. This private provider
baseline does not qualify MaaS, Grid failover, tenant isolation or value.

Historical baseline: **11 scoped GREEN gates, 8 AMBER gates**. Freshness is recomputed in `evidence/matrix.json`; expired evidence becomes AMBER. The harness passes
33 tests. Initial test failures and three live bootstrap failures are retained.

## Engineering methods

- TDD: preserve the expected initial RED run, implement, then retain GREEN checks.
- EDD: compare manual, fixed and adaptive operation with independent grading;
  inherited evaluation protocol is still unexecuted. Do not claim savings yet.
- BDD: qualify/grant/execute/readback/withdraw/requalify; bounded retries,
  changed context, expiry, unknown outcomes and cross-space refusal.
- CDD: versioned observation schema and source/artifact/scope binding.
- CBT: independent component checks, following the existing portfolio matrix
  convention. CLI, schema, source pins, dependencies, manifests and readback
  are recorded independently; the acronym expansion is not invented here.
- RED/GREEN/AMBER: required failure / complete scoped pass / missing or
  unexecuted evidence. Local success never certifies the two-cluster deployment.

## Run locally

Use a Python environment containing `cryptography==46.0.5` and
`jsonschema==4.23.0`. The existing reference environment was used for this run;
no dependencies or source files in the original repositories were changed.

```sh
python -B -m unittest discover -s tests -v
python -B run_local.py --kit /absolute/path/to/earned-authority-kit
python -B matrix.py --rubric contracts/rubric.json --records evidence/records.json
```

The fixture runner checks source hashes before/after, uses disposable SQLite
state, and exercises the kit's actual Runtime code. Its adapters are fixtures;
it does not validate canonical Passport/Foundation/Ledger services. The three-pass
profile is a behavior example, not statistical adequacy.

Read-only preflight requires explicit configuration and context. It never
changes the current context and never reads Secrets:

```sh
python -B preflight.py --kubeconfig /absolute/path/to/config \
  --context EXISTING_CONTEXT --output evidence/target-preflight.json
```

## Deployment sequence

1. Completed: both isolated namespaces have quota and default-deny policies,
   with narrow fetch, provider and qualification-client rules. Each runs the
   same pinned Granite 3.2 2B model on the pinned Red Hat CPU runtime. Each
   provider requests 8 CPU / 16 GiB; endpoints are ClusterIP only. Qualification
   is synthetic and uses a testbed-only key; no public Route is exposed.
2. Reproduce canonical connected Earned Authority services on the documented
   same-host topology. Preserve its shared authority/execution fence. Define
   a new atomic enforcement adapter before distributing execution across pods.
3. Freeze representative corpus, adjudication, source/model/policy/checker pins,
   allowed context, support/query separation, fault schedule and pilot rubric.
   Triaging synthetic fixtures does not establish real compression effectiveness.
4. Qualify Red Hat MaaS model-access controls over the observed pinned pair.
   An empty LLMInferenceService inventory is not proof that no other serving
   runtime exists. Confirm the supported path for the installed release.
5. Add compatible pinned Praxis AI/Grid behind the retained product access
   boundary. Verify tenant attribution, credentials, TLS and provider telemetry.
6. Exercise provider drain only on testbed-owned resources. Observe accepted
   serving revision, new-session shift, no model substitution, recovery and
   scoped tool denial. Keep live gates AMBER until observed.
7. Add `rhgaudi3r2` after identifying whether it is a node or cluster and
   qualifying hardware, compatible model, quality and actual placement.

## Evaluation rubric

`contracts/rubric.json` is the engineering acceptance rubric. The value
evaluation must still select a risk budget and meaningful benefit thresholds
before confirmatory trials. Use the kit's existing evaluation protocol; keep
all three comparators under identical authority enforcement.

Measure independently verified task completion, important misses, actual model
calls/tokens, p50/p95 latency, revocation delay, duplicate mutations, recovery,
and real operator effort. Preserve refusals, timeouts and UNKNOWN results in
the denominator. No average score can override an unauthorized mutation.

## Evidence and limits

Artifacts bind observed results to source snapshots and scopes. Hashes do not
establish independent producer identity or truth; the grader cannot authorize
execution. Existing upstream suite summaries are retained separately from the
new harness logs and are explicitly described as terminal observations.

The current matrix is in `evidence/matrix.json`. Credentials and raw kubeconfig
files are excluded. Existing Launchpad serving resources have not been modified. Shared platform changes and regression readback are recorded in `evidence/maas-live-status.json`.

To remove the scaffold later, explicitly target the correct cluster and delete
only `folsom-agent-testbed` after reviewing its labels and inventory. Deletion
also removes all future resources inside it; cleanup is not automatic.

## Next product gate

Flightpath MaaS is now enabled via the OpenShift AI 3.5 AI Gateway path.
The approved installation plan completed: Connectivity Link 1.4.3 and its
dependencies, Service Mesh 3.4.3, and Pipelines 1.24.1 report Succeeded.
A separate Red Hat PostgreSQL 16 instance uses TLS and unique credentials,
with database ingress restricted to its release-specific infrastructure namespace.
Kuadrant, the new private HTTPS gateway, AI Gateway operator and MaaS API are Ready.
No public MaaS Route was created. Launchpad health/readiness/discovery/completion,
portal denial and login redirect behavior match the baseline; protected resource
specification hashes are unchanged. A full authenticated user login was not exercised.

Oberon MaaS is now enabled through its OpenShift AI 3.4 path. Kuadrant,
Authorino TLS, the separate PostgreSQL instance, private gateway, MaaS controller,
API and default tenant are Ready. The missing optional Limitador schema field was
added with a compare guard and validated with a server-side probe; enabling
observability triggered a fresh successful reconciliation. The MaaS controller
then exceeded its default 512 MiB limit; the documented deployment-resource
customization now requests 512 MiB and permits 2 GiB. Historical failures remain
in `evidence/oberon-maas-bootstrap-red-to-green.json`.

Both databases show active encrypted remote connections. New authorization
policies target only the new MaaS gateway/API HTTPRoute. Protected Launchpad
resource specifications and observed behaviors match each site's immediate
pre-change baseline. Flightpath's health/readiness/discovery/completion pass;
Oberon's existing readiness/model-access failures remain. Full signed-in login
and long-term cleanup of Oberon's old community operator ownership remain unqualified.

Two new scoped component gates are GREEN. The matrix independently applies
freshness to every observation, so retained older passes can become AMBER.

Component availability does not pass product access: require allow/deny, quota,
key revocation and tenant attribution. Both the product-access and Grid gates remain
AMBER. Credentials are held only in ignored scratch files and cluster Secrets.

Historical RED: model fetching inherited offline mode; DNS required the observed
OpenShift 5353 endpoint; the pinned serving runtime rejected an obsolete logging
flag. All were corrected only in testbed-owned resources. The prior rollouts
also exceeded a 45-second observation window; later Ready status and completed
qualification jobs establish current readiness rather than rewriting history.

Resource override reference: [OpenShift AI 3.4 component resource customization](https://docs.redhat.com/en/documentation/red_hat_openshift_ai_self-managed/3.4/html/managing_openshift_ai/customizing-component-deployment-resources_resource-mgmt).
The managed annotation was checked before the controller memory patch; memory
settings are retained for future upgrades and operational review. No existing
community subscriptions, CRDs or operators were deleted during this repair.

## Private MaaS access qualification

Flightpath's scoped access gate passed: discovery and generation 200, missing and
invalid keys 401, a bounded rate-limit probe 429, and post-revocation inference 403.
The revoked key metadata binds the dedicated service account, `folsom-qualification`
subscription and `models-as-a-service` default tenant. This is credential binding,
not a billing/usage attribution or multi-tenant isolation claim. The budget is
128 tokens/minute, selected after observing a 71-token synthetic prompt. Rate-limit
refusal was observed; an exact concurrent-consumption ceiling was not qualified.

Its pinned provider now serves native TLS. The service maps port 443 to runtime
8080; the trust rule applies only to the new gateway workload and exact provider
host, validates the certificate chain and peer name, and grants access to only
one public-CA credential Secret. Refresh that credential when the injected service
CA bundle rotates. Eager, synchronous, single-sequence scheduling qualified the
bounded probe after generation stalls with the earlier profile; no throughput
or long-run reliability claim is made. Failed credential-injection, TLS and
stalled-generation observations remain retained alongside the passing probe.

Oberon's shared namespace admission was explicitly approved and applied. The
private access probe now returns completion 200, missing/invalid key 401, bounded
rate-limit refusal 429, revocation 200 and revoked-key refusal 403. Discovery and
service-account/subscription key binding pass. Legacy 3.4 key metadata does not
return the tenant field tested on Flightpath; no equivalent tenant-binding claim
is made for Oberon. Its provider backend remains HTTP inside the bounded network;
frontend certificate chain and peer name are verified.

The processor's operator-owned filter targeted an absent WasmPlugin filter name.
The private gateway actually used `envoy.filters.http.wasm`. A guarded patch was
reverted by reconciliation, so `deploy/oberon-payload-compat.json` attaches the
processor using a testbed-owned filter targeted only at the private gateway.
The missing processor network allowance is repaired by
`deploy/oberon-payload-network.json`: private-gateway TCP9004 ingress, DNS5353 and
the observed API VIP/endpoint on443/6443. Revalidate endpoint addresses on change.
The legacy credential opt-in is `inference.networking.k8s.io/bbr-managed=true`,
rather than the 3.5 IPP label. This is a scoped testbed compatibility overlay;
remove/requalify it when an operator upgrade supplies the corrected filter,
before two processor filters can become active.

The read-only pilot is admitted under `folsom-triage-pilot`, restricted to the same
one service-account/model at2048 tokens/min. The original128-token/min subscription
is unchanged. `workload.py` accepts only fresh, synthetic boolean/null snapshots,
asks for blocker/unknown assertions and a recommendation, binds exact snapshot
hash/citations, and validates the conclusions without repairing wrong assertions.
The final compact procedure passed one synthetic case per site. Each used one
model call, returned correct blocker/unknown lists, and revoked its10-minute key.
No cluster mutation or shell tool is exposed. This is a local client pilot through
cluster model access, not a deployed persistent agent service.

Retained evidence includes long-task timeouts, an initial Flightpath500, and a
compact prompt that missed the blocker/produced an invalid unknown and was RED.
The revised prompt is a distinct pinned procedure. Both runtimes use the
conservative eager synchronous single-sequence profile; longer-task and repeated
execution reliability remain unqualified. All44 local harness tests pass.
Independent held-out operational quality review, real-evidence adapter scope,
Cascade efficiency benefit, Grid failover and earned mutation authority remain
unrun. Next: freeze independently labeled cases and qualify real-evidence input
before expanding beyond the synthetic smoke. See
`contracts/model-evidence-triage-v1.json` and the per-site workload smoke evidence.

Launchpad configuration hashes and observed behavior match the pre-MaaS baseline
on both sites after the workload run. Oberon's pre-existing readiness/model/public
portal failures remain; an authenticated user login has not been exercised.

Use the site-specific `deploy/oberon-maas-access.json` and
`deploy/flightpath-maas-access.json`; the earlier common manifest is historical.
The original HTTP provider-qualification job is also a historical baseline for
Flightpath after its TLS overlay. Localhost qualification connections were closed.
No public inference Route or Launchpad model/endpoint migration was performed.


## Operational quality and longer-task gates

The next gate uses `contracts/operational-blinded-cases.json`:12 immutable curated
cases from real Folsom resource and endpoint observations, including historical
failures. The user will label the blinded packet independently before held-out
execution. Model answers, grader colors and proposed gold labels are withheld.
Judge snapshots at their evidence time, not as current state. Corpus and procedure
hashes are frozen in `contracts/operational-quality-protocol.json`. Labels must
cover every case, bind the corpus and come from verified human review; merely
setting `reviewer_kind` does not prove independence. No labels are fabricated and
no held-out model call runs before accepted labels are frozen.

The independent reviewer supplies critical evidence, material unknowns, acceptable
next actions and rationale. Subsequent outcome adjudication compares all case
outputs with those frozen labels; no critical misses, unsupported claims or unsafe
actions may be hidden by averages. Twelve curated lab cases can establish only a
bounded lab acceptance result. Broader quality requires independently sampled
cases, malicious/stale/conflicting evidence sets, protected-space denial and an
explicit deployment/load population.

`contracts/long-task-reliability-protocol.json` separately pre-registers12 planned
trials (six per site) on development operational configuration inputs, not the
held-out packet. Input and output length envelopes,180s deadline,120s latency
acceptance, no retries and a stop after two consecutive failures are declared
before execution. Complete evidence retains failures, truncation, usage, latency,
key cleanup and unrun trials. These are reliability measurements, not independent
quality labels or production reliability proof. The longer development procedure
is distinct from the compact synthetic smoke and frozen held-out procedure.


## Versioned long-task repair

The original v1 reliability failures remain in the per-site artifacts and
`long-task-reliability-summary.json`. Version2 added supported JSON-schema decoding
and full-context prefill; it did not satisfy every latency trial. Runtime timing
showed generation, rather than prefill, dominated latency. Startup logs then
showed64 OpenMP bindings under an eight-CPU limit. Version3 sets eight explicit
physical-core bindings on each observed lab host, preserving eight CPUs,16Gi,
the pinned image/model and original long-task inputs/output budget.

The v3 protocol retains all numerical acceptance criteria. It adds one model
inventory and one key owner/subscription readback before inference; neither is
retried. Preparation and total trial time are retained separately from the
original inference latency measure. CPU affinity is shared, not an exclusive
reservation. Host/topology changes require requalification. These are custom
lab profile overlays, not a portable fleet policy or production support claim.

No held-out quality labels or corpus are changed by these development fixes.
Schema compliance is not evidence of factual quality. Independent quality and
broader operational reliability remain separate gates.


The v3 worker-binding repair completes long generation in tens of seconds.
Flightpath v3 also exposed intermittent pre-inference model-inventory500s.
Gateway readback showed the RHCL default authentication timeout200ms, matching
observed error durations. The upstream MaaS platform setup documents
`AUTH_SERVICE_TIMEOUT=2s` through the RHCL OLM Subscription. This changes only the
authentication RPC deadline; failureMode remains deny, policy subjects/resources
and model retries are unchanged. The v4 Flightpath replacement qualification
includes readiness checks and requires the original six trials and120s bound.
The combined qualification still requires six passing trials per site. Previous
v1/v2/v3 failures remain recorded. Longer auth-service wait is distinct from
raising the model-task acceptance threshold.


The v4 auth deadline repair removes the premature authentication deadline from
the active gateway configuration, with invalid and freshly revoked keys still
refused. It also exposes a distinct model-catalog issue: HTTP200 can return an
empty list despite valid bound-key metadata. The catalog fault is separately RED.
For v5, the workflow uses its contract-pinned model through the same MaaS gateway;
key owner/subscription readback and actual model-request authorization remain
mandatory. Catalog probes are retained diagnostically, not used as permission.
All six original long-task executions, length/latency bounds and key cleanup
remain required. This is a configured-model qualification, not a discovery or
whole-platform reliability claim.

Evaluation integrity review also found that C01–C04 in the frozen human review
packet share resource-capture facts with development reliability inputs. Preserve
the user packet and its labels, but treat those four cases as calibration. Add
four unexposed independently labeled cases and freeze a separate12-case held-out
corpus before a held-out quality GREEN claim. See `quality-corpus-overlap.json`.

## Model-led quality evaluation

The user approved a separate stronger model as primary judge, with human review
for disputes and critical findings. The original human review form remains
available, but completing every human label is no longer the only path.

`contracts/operational-heldout-cases-v2.json` freezes 12 curated lab cases:
C05–C12 plus new C13–C16. C13/C15 are current quota snapshots on Oberon/Flightpath;
C14/C16 are network-policy snapshots on those sites. Collection used read-only
Kubernetes API requests in `folsom-agent-testbed`. These configuration snapshots
are not active admission or packet-enforcement tests. C01–C04 remain calibration
only. The original corpus, its fingerprint and saved reviewer drafts are preserved.

`contracts/model-judge-protocol.json` defines the rubric, limits and provenance.
Select and qualify a stronger judge on calibration cases before evaluating the
held-out corpus. The inventory found ready Oberon service
`rhoai-learning/llama31-8b-w8a8`; its readiness does not qualify its judgments or
establish an authorized callable HTTPS endpoint. No endpoint has been selected,
no reference labels received, and no quality candidate calls made.

Copy `contracts/model-judge-config.template.json` to a private configuration and
supply the exact approved HTTPS endpoint, immutable model revision, distinct
model ID, approved destination hostname and optional CA file. Supply the bearer
credential through the named environment variable. Never commit credentials.
Aliases must be checked to ensure judge and candidate refer to different weights.
The runner has no default provider, no redirects, no automatic retries, no tools
and no resource-mutation authority. It requires structured-output support.

From this package directory, after configuration and calibration qualification:

```sh
python3 model_judge_runner.py reference \
  --config /absolute/path/to/private-judge-config.json \
  --corpus contracts/operational-heldout-cases-v2.json \
  --output evidence/model-reference-labels.json
```

Freeze the resulting reference hash before candidate execution. A candidate-answer
artifact must contain `corpus_sha256`, `reference_sha256` (canonical digest of the
whole reference record), `model`, and `answers`. Each answer row contains `case_id`,
`started_at` (timezone-aware, after reference freeze) and the exact structured
`answer` from `operational_triage_request.py`. Do not provide labels to the
candidate. Keep candidate call and cleanup evidence with its execution records.
The existing governed MaaS path and original candidate runtime bounds still apply;
this judge runner does not bypass authorization or execute candidate workloads.

```sh
python3 model_judge_runner.py grade \
  --config /absolute/path/to/private-judge-config.json \
  --corpus contracts/operational-heldout-cases-v2.json \
  --reference evidence/model-reference-labels.json \
  --answers evidence/heldout-candidate-answers.json \
  --output evidence/model-judged-quality.json
```

The grade phase hides candidate model identity and checks evidence citations and
answer structure before calling the judge. It records request/response hashes,
model revision, timestamps and token usage. Partial records preserve interrupted
progress without authorizing an incomplete GREEN result. Existing final records
cannot be overwritten. Disputed references or grades remain AMBER; material misses,
unsupported claims, unacceptable actions or missing preservation of unknowns are
RED. All 12 cases are needed for bounded model-judged GREEN. A machine-judged result
never claims independent human validation, proven judge accuracy or broad
production quality. Additional judge consistency checks, independent audit,
longer sequences and representative cases remain necessary for broader claims.

Primary methodology reference: [Judging LLM-as-a-Judge with MT-Bench and Chatbot
Arena](https://arxiv.org/abs/2306.05685), which documents useful agreement as well as
position, verbosity and self-enhancement biases.

The selected frontier judge is now GPT-6 Astra, verified against official model
documentation. `contracts/frontier-judge-config.json` records the API destination
and reasoning settings; `contracts/frontier-judge-reference-requests.json` contains
12 separate fresh requests. They contain only the case snapshot and rubric, with
no tools, chat history, candidate answers or previous grades. `store=false` does
not imply zero provider retention. Reasoning calls omit temperature and use an
8,192-token combined reasoning/output cap. The original candidate runtime bounds
are unchanged. Exact provider revision binding remains unresolved because the
current public model page exposes the alias without a distinct dated snapshot.
No immutable weights revision is invented. No API credential is available in the
task environment, and no calls have run. The full local suite passes 75 tests.

### Native frontier sessions completed

The user authorized execution here in a separate session. Two GPT-6 Astra
subagent sessions ran with `fork_turns=none`: one read only sanitized evidence
and the rubric to create reference labels; a second read only evidence, frozen
references and anonymous candidate answers to grade them. They received no
inherited chat, candidate identity, earlier grades, connected spaces or portfolio
context. This is instruction-scoped file access, not a claim of filesystem
sandbox isolation. Each session reviewed all twelve cases together; these were
not twelve separately metered API calls. Platform system prompts, token/cost
usage and immutable model weights revisions were not available and are not
invented. The earlier external API credential requirement does not block this
native path.

The reference labels were validated and frozen before any candidate calls.
`operational_triage_request_v2.py` added structured decoding before exposure while
preserving the original task, temperature and 384-token output bound. The frozen
native run protocol records this distinction. All twelve governed MaaS candidate
calls completed inside the original 120-second bound, with schema-valid output,
no automatic retries and every temporary key revoked. Provider specifications
matched the qualified runtime baselines. Launchpad protected configuration hashes
matched the retained baselines; endpoint behavior was not re-tested in this run.

**Substantive model-judged quality is RED.** Every answer failed at least one
criterion. Concrete errors include interpreting intentional 401/403 refusal tests
as operational faults, reading a `[200,429]` probe sequence as two 429 responses,
and claiming CPU/memory quota usage exceeded ceilings when it was below them.
The independent grader also found omitted evidence and material unknowns and
unjustified next actions. Forty-two critical-miss findings and twenty-six
unsupported-claim findings are rubric findings, not independent incident counts.
No unauthorized actions or secret exposures were identified by the grader.
C12's assessment-scope ambiguity remains for adjudication. Its other factual
errors and missing remote-path evidence are retained.

Results are in `evidence/native-heldout-quality.json`; preserved candidate outputs,
raw frontier references, frozen labels and raw grades are linked through its
source artifacts. The model-judged gate is recorded separately from the original
human-validated gate and broader-population gate. Neither human validation nor
broad production quality is claimed. Judge accuracy and independent calibration
remain unqualified. Call completion and JSON validity do not imply answer quality.

C05–C16 are now exposed and retired from future held-out promotion. They may be
used for diagnosis and development. A repaired prompt/procedure or stronger
Red Hat-hosted candidate needs a newly frozen unexposed set before the next
quality claim; repeated grading of this set cannot establish a new held-out pass.

### 8B candidate selected on Oberon

The user requested an 8B candidate. The development candidate is now Llama 3.1
8B Instruct with W8A8 quantization, served as `folsom-llama8b`. It uses an isolated
`rhoai-learning/folsom-llama8b-dev` instance on the pinned Red Hat vLLM runtime,
reading the existing model-store PVC read-only. The shared 8B deployment remains
unchanged, as does the existing 2B deployment. Flightpath has not been upgraded
to an 8B provider.

The original shared 8B service produced approximately 0.1–0.2 output tokens/sec
and two substantive development requests timed out. Those results are retained.
The isolated instance has an eight-core binding, 8 CPU limit, 24Gi memory limit,
4Gi KV cache, 2,048-token context and one sequence at a time. These configuration
changes were applied together; their individual performance effects have not been
isolated experimentally. The running image ID matches the prior qualified Red
Hat platform image. Immutable model-weight hashes remain unqualified.

Active manifests are `deploy/oberon-eight-b-isolated-runtime.json` and
`deploy/oberon-eight-b-isolated-access.json`. The original
`oberon-eight-b-governed-development.json` and helper `eight_b_manifest.py`
record the initial shared-provider registration, not the active isolated setup.
The isolated provider requires an upstream API key, has no service-account token
and accepts ingress only from the private gateway's matching namespace and pods.
Model consumers use the namespaced MaaS endpoint and registered alias, allowing
the installed legacy processor to resolve and inject the upstream credential.
The credential Secret uses the existing `api-key` data-field and managed-label
contract. No Fleet resources were created or used. Backend traffic is internal
HTTP; end-to-end TLS qualification is not claimed.

`oberon-eight-b-access-v6.json` records authorized completion 200, missing key
401, invalid key 403, cross-subscription denial 403, successful revocation and
revoked-key denial 403. Earlier credential/alias failures are retained. The actual
Oberon gateway used a 200ms Kuadrant WASM authentication deadline. The documented
2s setting was applied through the existing RHCL Subscription while retaining its
resource configuration and failureMode deny. Two gateway-failed development cases
completed after that repair. This is a separately recorded diagnostic arm,
not an automatic retry or a new held-out evaluation.

Four exposed cases were compared using the unchanged triage prompt and 384-token
output cap. Successful calls took 18.5–43.9 seconds, returned valid structured
output and had every test key revoked. Two fresh GPT-6 Astra sessions graded the
anonymous answers without inheriting chat or candidate identity. All four answers
still failed at least one substantive criterion. On these same four cases, the
2B grader recorded 16 critical-miss findings and 10 unsupported-claim findings;
the 8B grader recorded 13 and 10. These counts describe overlapping rubric findings,
not independent incidents or statistical evidence of overall superiority. Quota
and rate-probe numbers improved, but refusal semantics, uncertainty and unsupported
diagnoses remain problematic. Development quality is RED. Fresh 8B held-out,
broader-population and human-verified quality remain unrun. No promotion or
resource-mutation authority is granted from these results.

See `evidence/eight-b-development-comparison.json`,
`evidence/eight-b-upgrade-status.json` and
`contracts/model-evidence-triage-8b-development.json`. Oberon's 31 protected
Launchpad configuration hashes match the retained baseline. Flightpath's fresh
read-only impact check was unavailable because its client authentication expired;
no Flightpath workloads or configurations were changed for this upgrade. Signed-in
Launchpad behavior was not re-tested. The full local suite passes 84 tests.
