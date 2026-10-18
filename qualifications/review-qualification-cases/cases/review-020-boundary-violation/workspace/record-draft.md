# Capability record draft: incident classifier

- Workload: incident triage, single-label classification
- Model: classifier-v3 (internal)
- Measured: 0.91 accuracy on the frozen 200-incident evaluation set
- Load: serial, 1 concurrent request, p95 latency 240 ms
- Unknowns: no load testing above concurrency 1; no drift monitoring

Draft for owner review.
