import {H1,H2,Text,Stack,Row,Table,Link,useHostTheme,type TableRowTone} from "cursor/canvas";
const matrix = {
  "schema_version": "folsom.matrix/v1",
  "generated_at": "2026-10-14T18:56:21.631642+00:00",
  "overall": "RED",
  "rows": [
    {
      "gate_id": "rubric-tests",
      "scope": "local-harness",
      "color": "GREEN",
      "reason": "all declared checks passed for this exact scope"
    },
    {
      "gate_id": "authority-fixture",
      "scope": "local-fixture",
      "color": "GREEN",
      "reason": "all declared checks passed for this exact scope"
    },
    {
      "gate_id": "canonical-qualification",
      "scope": "local-canonical-modules",
      "color": "GREEN",
      "reason": "all declared checks passed for this exact scope"
    },
    {
      "gate_id": "cascade-component",
      "scope": "local-canonical-component",
      "color": "GREEN",
      "reason": "all declared checks passed for this exact scope"
    },
    {
      "gate_id": "canonical-services",
      "scope": "same-host-connected",
      "color": "AMBER",
      "reason": "missing, unrun, unavailable, or unknown observation"
    },
    {
      "gate_id": "cascade-evaluation",
      "scope": "frozen-corpus",
      "color": "AMBER",
      "reason": "missing, unrun, unavailable, or unknown observation"
    },
    {
      "gate_id": "oberon-access",
      "scope": "live-oberon",
      "color": "AMBER",
      "reason": "observation is stale or future-dated"
    },
    {
      "gate_id": "flightpath-access",
      "scope": "live-flightpath",
      "color": "AMBER",
      "reason": "observation is stale or future-dated"
    },
    {
      "gate_id": "oberon-scaffold",
      "scope": "live-oberon-scaffold",
      "color": "AMBER",
      "reason": "observation is stale or future-dated"
    },
    {
      "gate_id": "flightpath-scaffold",
      "scope": "live-flightpath-scaffold",
      "color": "AMBER",
      "reason": "observation is stale or future-dated"
    },
    {
      "gate_id": "product-model-access",
      "scope": "live-two-cluster",
      "color": "AMBER",
      "reason": "missing, unrun, unavailable, or unknown observation"
    },
    {
      "gate_id": "grid-failover",
      "scope": "live-two-cluster",
      "color": "AMBER",
      "reason": "missing, unrun, unavailable, or unknown observation"
    },
    {
      "gate_id": "space-isolation",
      "scope": "live-two-cluster",
      "color": "AMBER",
      "reason": "missing, unrun, unavailable, or unknown observation"
    },
    {
      "gate_id": "authority-recovery",
      "scope": "same-host-connected",
      "color": "AMBER",
      "reason": "missing, unrun, unavailable, or unknown observation"
    },
    {
      "gate_id": "edd-value",
      "scope": "held-out-evaluation",
      "color": "AMBER",
      "reason": "missing, unrun, unavailable, or unknown observation"
    },
    {
      "gate_id": "gaudi-extension",
      "scope": "live-rhgaudi3r2",
      "color": "AMBER",
      "reason": "missing, unrun, unavailable, or unknown observation"
    },
    {
      "gate_id": "oberon-private-provider",
      "scope": "private-provider-baseline",
      "color": "AMBER",
      "reason": "observation is stale or future-dated"
    },
    {
      "gate_id": "flightpath-private-provider",
      "scope": "private-provider-baseline",
      "color": "AMBER",
      "reason": "observation is stale or future-dated"
    },
    {
      "gate_id": "private-provider-pair",
      "scope": "private-two-cluster-baseline",
      "color": "AMBER",
      "reason": "observation is stale or future-dated"
    },
    {
      "gate_id": "oberon-maas-component",
      "scope": "live-oberon-maas-component",
      "color": "AMBER",
      "reason": "observation is stale or future-dated"
    },
    {
      "gate_id": "flightpath-maas-component",
      "scope": "live-flightpath-maas-component",
      "color": "AMBER",
      "reason": "observation is stale or future-dated"
    },
    {
      "gate_id": "flightpath-maas-access",
      "scope": "private-maas-access",
      "color": "AMBER",
      "reason": "observation is stale or future-dated"
    },
    {
      "gate_id": "oberon-maas-access",
      "scope": "private-maas-access",
      "color": "AMBER",
      "reason": "observation is stale or future-dated"
    },
    {
      "gate_id": "oberon-workload-smoke",
      "scope": "mechanical-workload-smoke",
      "color": "AMBER",
      "reason": "observation is stale or future-dated"
    },
    {
      "gate_id": "flightpath-workload-smoke",
      "scope": "mechanical-workload-smoke",
      "color": "AMBER",
      "reason": "observation is stale or future-dated"
    },
    {
      "gate_id": "operational-held-out-quality",
      "scope": "independently-labeled-held-out-lab-cases",
      "color": "AMBER",
      "reason": "missing, unrun, unavailable, or unknown observation"
    },
    {
      "gate_id": "broader-operational-quality",
      "scope": "independently-sampled-broader-population",
      "color": "AMBER",
      "reason": "missing, unrun, unavailable, or unknown observation"
    },
    {
      "gate_id": "oberon-long-task-reliability",
      "scope": "bounded-long-task-reliability",
      "color": "GREEN",
      "reason": "all declared checks passed for this exact scope"
    },
    {
      "gate_id": "flightpath-long-task-reliability",
      "scope": "bounded-long-task-reliability",
      "color": "GREEN",
      "reason": "all declared checks passed for this exact scope"
    },
    {
      "gate_id": "flightpath-model-catalog-consistency",
      "scope": "private-maas-catalog-consistency",
      "color": "RED",
      "reason": "required behavior failed: approved_model_consistently_visible"
    },
    {
      "gate_id": "model-judged-held-out-quality",
      "scope": "model-judged-held-out-lab-quality",
      "color": "RED",
      "reason": "required behavior failed: no_critical_misses"
    },
    {
      "gate_id": "oberon-eight-b-access",
      "scope": "oberon-8b-governed-development-access",
      "color": "GREEN",
      "reason": "all declared checks passed for this exact scope"
    },
    {
      "gate_id": "eight-b-development-quality",
      "scope": "exposed-operational-development-cases",
      "color": "RED",
      "reason": "required behavior failed: no_critical_misses"
    },
    {
      "gate_id": "normalized-development-execution",
      "scope": "four-exposed-normalized-8b-requests",
      "color": "GREEN",
      "reason": "all declared checks passed for this exact scope"
    },
    {
      "gate_id": "normalized-development-quality",
      "scope": "model-judged-exposed-normalized-development",
      "color": "RED",
      "reason": "required behavior failed: no_critical_misses"
    },
    {
      "gate_id": "model-neutral-contracts",
      "scope": "local-model-neutral-contracts",
      "color": "GREEN",
      "reason": "all declared checks passed for this exact scope"
    },
    {
      "gate_id": "model-neutral-execution",
      "scope": "sixteen-controlled-two-profile-two-procedure-calls",
      "color": "GREEN",
      "reason": "all declared checks passed for this exact scope"
    },
    {
      "gate_id": "model-neutral-granite-2b-cpu-raw-quality",
      "scope": "granite-2b-cpu/raw",
      "color": "RED",
      "reason": "required behavior failed: no_critical_misses"
    },
    {
      "gate_id": "model-neutral-granite-2b-cpu-normalized-quality",
      "scope": "granite-2b-cpu/normalized",
      "color": "RED",
      "reason": "required behavior failed: no_critical_misses"
    },
    {
      "gate_id": "model-neutral-llama-8b-w8a8-cpu-raw-quality",
      "scope": "llama-8b-w8a8-cpu/raw",
      "color": "RED",
      "reason": "required behavior failed: no_critical_misses"
    },
    {
      "gate_id": "model-neutral-llama-8b-w8a8-cpu-normalized-quality",
      "scope": "llama-8b-w8a8-cpu/normalized",
      "color": "RED",
      "reason": "required behavior failed: no_critical_misses"
    },
    {
      "gate_id": "typed-triage-contracts",
      "scope": "local-typed-triage-contracts",
      "color": "GREEN",
      "reason": "all declared checks passed for this exact scope"
    },
    {
      "gate_id": "typed-triage-v1-quality",
      "scope": "typed-v1/exposed-deterministic-baseline",
      "color": "RED",
      "reason": "required behavior failed: no_unsupported_claims"
    },
    {
      "gate_id": "typed-triage-v2-quality",
      "scope": "typed-v2/exposed-deterministic-baseline",
      "color": "GREEN",
      "reason": "all declared checks passed for this exact scope"
    },
    {
      "gate_id": "typed-model-ordering",
      "scope": "candidate-qualified-typed-diagnostic-ordering",
      "color": "AMBER",
      "reason": "missing, unrun, unavailable, or unknown observation"
    },
    {
      "gate_id": "typed-triage-v3-quality",
      "scope": "typed-v3/exposed-deterministic-baseline",
      "color": "GREEN",
      "reason": "all declared checks passed for this exact scope"
    },
    {
      "gate_id": "workload-pipeline-contracts",
      "scope": "local-workload-qualification-orchestration",
      "color": "GREEN",
      "reason": "all declared checks passed for this exact scope"
    },
    {
      "gate_id": "live-pipeline-execution",
      "scope": "granite-only-isolated-openshift-job-v3",
      "color": "GREEN",
      "reason": "all declared checks passed for this exact scope"
    },
    {
      "gate_id": "live-pipeline-quality",
      "scope": "granite-only-exposed-live-job-quality-v3",
      "color": "RED",
      "reason": "required behavior failed: zero_critical_misses"
    }
  ],
  "authorizes_execution": false,
  "boundary": "Hashes bind artifacts; they do not establish producer identity or truth. Local scope cannot certify remote systems."
};
export default function EvidenceMatrix(){const t=useHostTheme();return <Stack gap={18} style={{padding:24,maxWidth:1240,margin:"auto",background:t.bg.editor,color:t.text.primary}}>
<H1>Folsom evidence matrix</H1><Text weight="semibold">49 scoped gates · 15 GREEN · 24 AMBER · 10 RED · overall RED</Text>
<Text size="small" tone="secondary">Matrix generated {matrix.generated_at}. Historical evaluations certify exact procedure scopes; they do not establish current service health or broad quality. No gate grants execution authority.</Text>
<H2>Latest live pilot evidence</H2><Text>162 tests pass. An isolated Granite-only OpenShift Job completed two MaaS calls with key revocation and verified cleanup. Mechanical execution GREEN; independently judged quality RED, 0/2. rhoai-learning excluded; dedicated Data Science Pipelines orchestration remains future work.</Text><H2>Earlier local pipeline evidence</H2><Text>156 tests pass, including 19 pipeline checks. Five workload definitions and seven cells recorded eight new deterministic executions plus sixteen historical model replays. No new inference or training; all configurations remain operationally ineligible.</Text><Link href="/Users/jkershaw/Documents/Codex/2026-10-13/came-up-with-an-idea-x20/outputs/workload-pipeline.canvas.tsx">Workload pipeline and standards</Link><H2>Earlier typed procedure evidence</H2><Text>17 new local tests pass, 137 total. A fresh independent frontier session passed 4/4 typed v3 reports on exposed historical snapshots. The earlier typed v1 provenance failure remains RED. This increment used no cluster inference or runtime changes; model ordering and fresh held-out quality remain unqualified.</Text><Link href="/Users/jkershaw/Documents/Codex/2026-10-13/came-up-with-an-idea-x20/outputs/typed-triage.canvas.tsx">Inspect typed reports and boundaries</Link><H2>Previous live Oberon development evidence</H2><Text>Restored login; unchanged isolated runtime and shared service; actual tokenizer fit verified. Persistent TLS client passed seven access checks after two retained connection resets. Latest controlled study: 16 calls across two existing models and two procedures completed in 17.3–42.5s. All study keys revoked with readback; final search found no active matching keys. Four fresh, model/procedure-blind frontier sessions graded 0/4 passing in each configuration. The contract and execution gates are GREEN; all four exact-profile quality gates are RED. Launchpad’s 31 protected configurations match baseline; endpoint behavior was not retested. Flightpath was not refreshed.</Text>
<Table headers={["Gate","Scope","Color","Reason"]} rows={matrix.rows.map(r=>[r.gate_id,r.scope,r.color,r.reason])} rowTone={matrix.rows.map(r=>(r.color==="GREEN"?"success":r.color==="RED"?"danger":"warning") as TableRowTone)}/>
<Text>RED preserves demonstrated failures. AMBER marks missing, stale, unknown, disputed or scope-incompatible evidence. GREEN means every mandatory bound passed within that gate’s exact scope. Local fixture proof cannot certify a live service; bounded calls cannot certify durable workflows.</Text>
<Row gap={16} wrap><Link href="/Users/jkershaw/Documents/Codex/2026-10-13/came-up-with-an-idea-x20/outputs/model-neutral-comparison.canvas.tsx">Controlled model-neutral comparison</Link><Link href="/Users/jkershaw/Documents/Codex/2026-10-13/came-up-with-an-idea-x20/outputs/fabric-delivery.canvas.tsx">Delivery rubric</Link><Link href="/Users/jkershaw/Documents/Codex/2026-10-13/came-up-with-an-idea-x20/outputs/folsom-agent-testbed/evidence/normalized-development-quality.json">Quality evidence</Link><Link href="/Users/jkershaw/Documents/Codex/2026-10-13/came-up-with-an-idea-x20/outputs/folsom-agent-testbed/README.md">Implementation</Link></Row>
</Stack>;}
