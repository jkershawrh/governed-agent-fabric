# Bounded read-only workload qualification

The runnable workload is an operational assessment of the isolated Oberon provider. Each stage recollects Deployment readiness, runtime image, namespace quota and an exact service-account permission review; classifies six narrow questions; records the deterministic contract; asks the same 8B model to render that contract; and revokes its owner/subscription-bound MaaS key with readback. No deployments, quotas, subscriptions or authority grants change.

The model is a renderer of an already computed contract. The deterministic path and model fidelity are evaluated separately. Neither result establishes independent model reasoning, industry-task value, producer attestation or production eligibility. The initial operational snapshot is independently labeled by one freshly initialized model grader without candidate predictions. Later refreshed snapshots are checked against the deterministic classifier, not new independent labels. Six questions reuse four observations and include two counterfactual requests; this is development screening, not a held-out incident sample.

## Frozen run

Three trajectories contain two stages each, with at least 65 seconds of total trajectory duration and 65 seconds between serial starts. Each stage has a 180-second observed elapsed budget and an inference HTTP timeout of 120 seconds. There are six serial calls followed by two simultaneous client calls. The existing engine still has `max_num_seqs=1`; the paired probe measures queueing, not parallel model execution. Each prompt must tokenize to at most 600 tokens and output is capped at 384. The pair's conservative rate bound is 1,968 tokens, below the unchanged 2,048-token/minute subscription.

The declared serial HTTP p95 threshold is 60 seconds for development screening, not a production SLO. With six serial samples, nearest-rank p95 is the maximum and cannot characterize a population tail. Existing weights are warm; cold-start behavior is untested. Quality, truncation, errors, skipped dependent stages and credential failures remain in the planned denominator of eight calls.

The exact profile, rules, initial labels, sources and success criteria are frozen in [the protocol](../contracts/bounded-qualification-protocol-v1.json). New snapshots and checkpoint bindings are retained. Frozen source changes prevent execution. Model inference uses the verified MaaS TLS gateway; native metrics are read locally inside the owned provider container, with no inference bypass.

## Evidence and recovery boundaries

Client HTTP elapsed time includes local forwarding setup and gateway transport, but excludes key acquisition and revocation. Stage elapsed includes collection, tokenization, credentials and inference. Native vLLM counters measure request count, queue-time sums, end-to-end latency and time-to-first-token sums where available. Their deltas can be attributed to this probe only if the server request-count delta matches the probe's calls. Resource snapshots retain Kubernetes metric timestamps and rolling windows; samples may miss peaks and the observer itself adds overhead. No resource-envelope claim follows from configuration alone.

Intent and completed checkpoints are exclusively created and file-synced. A completed stage can be read on process restart; an incomplete intent blocks automatic retry. Pre-dispatch cancellation creates a cancelled checkpoint with zero key acquisition and model calls. These are client checkpoint properties. The probe does not prove host power-loss durability, upstream request cancellation, recovery from a network timeout after server acceptance, or duplicate prevention in a mutating business tool.

The provider namespace and rhoai-learning exclusion remain unchanged. API reads verify the captured cluster CA; the bootstrap and unsigned producer-receipt limitations still apply. Classification never grants execution authority. Long-task reliability outside these three bounded two-stage trajectories, broader workload quality, failover and placement remain separate unqualified scopes.

## Recorded result

Exact contracts: **8/8**. Serial client HTTP nearest-rank p95 was 47.946727874921635 seconds; paired HTTP times were [89.81053754198365, 45.71974983392283] seconds. Native counters, resource samples, trajectory timings and each check are in [the full report](../evidence/bounded-qualification-summary-v1.json). All trial credentials were reconciled; completed stage resume dispatched zero new calls, pre-dispatch cancellation acquired zero keys and ambiguous intent refused dispatch. The local suite passes 213 tests. Original unassisted 8B task quality and broader reliability gates are preserved.
