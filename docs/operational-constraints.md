# Operational resource and permission constraints

The pipeline now has an `operational-constraints` adapter alongside fictional industry-policy classification. The read-only observer collects only the isolated Oberon provider's Deployment, Pod runtime-image digest, ResourceQuota and an exact workload-service-account permission review. It refuses a different API endpoint, namespace or provider Pod UID. It explicitly verifies API TLS using the captured cluster CA and discards credentials, environment values, annotations and raw messages.

The trust bootstrap matters: that public CA was acquired through the existing authorized session. It is not independently attested out of band. Receipts are unsigned collector assertions with integrity digests, UID/resourceVersion bindings and timestamps. Hashes alone cannot authenticate a producer. Production trust is still unqualified.

## Constraint classes

- Readiness: current observed Deployment generation and reported available replicas. This does not prove inference correctness or latency.
- Runtime image: an exact observed pinned image digest. This does not rehash or certify the model weights.
- Quota: normalize quantities and compare reported usage plus the proposed increment against each supplied hard dimension. This does not prove admission, node capacity, scheduling or runtime success.
- Permission: exact Kubernetes subject, verb, resource and namespace. A permission review does not grant rights, a MaaS subscription or business-action authority.
- Performance: unresolved when no registered measured observation evaluator exists. Deployment readiness cannot substitute for a p95 latency measurement.

Evidence is unresolved if its recorded digest fails, transport assertion is absent, namespace is excluded, timestamp is future/stale, quantity is unsupported, generation is unobserved, or permission scope differs. Default freshness is 300 seconds. Classification always has `authorizes_execution: false`.

## Recorded development snapshot

Six questions use four actual API observations. Two questions propose additional pods against the real reported quota; no admission was attempted. They are not six independent incidents, operational workload outcomes or a held-out population.

A fresh separately initialized frontier-model grader received only the blinded packet and rubric, without candidate predictions or repository history. Its file-access restriction was an instruction, not OS isolation; exact model revision and producer identity are not independently attested. It labeled readiness, runtime image match and a 1-core/1-GiB quota increment satisfied; a duplicate 8-core/24-GiB provider request and create-pod permission violated; and a p95 inference-latency claim unresolved. The deterministic pipeline matched all six labels. A correctly detected violation passes classification correctness while blocking that proposed operation.

The original snapshot is evaluated at its frozen collection time for reproducibility. That result never establishes current admission. Any future action must recollect and classify at the actual decision time. Later source changes or elapsed freshness cannot inherit the historical result. The pipeline remains development-only with eligibility false. Real-world quality, independent human labels, representative operational cases, producer attestation, load and long-task reliability remain separate gates.

## Recollect safely

Use `operational_observer.py` with an explicit workspace kubeconfig, API CA file, the isolated profile and a new output path. The observer creates its output exclusively and makes no persistent resource changes. Kubernetes permission review is read-only with respect to application and authorization state. Feed current time to `operational_constraints.classify` for a current preview; use a frozen time only for explicitly labeled historical evaluation.

The scoped namespace and 8B provider remain unchanged. Launchpad and rhoai-learning resources are not queried or mutated by this collector.

The full suite passes 205 tests. RED-first logs for the classifier and adapter are retained. A second read-only collection produced a [current-time preview](../evidence/operational-current-preview-v2.json) with an explicit five-minute expiry. That refreshed preview is ungraded, grants no authority and preserves the original independently labeled historical snapshot.
