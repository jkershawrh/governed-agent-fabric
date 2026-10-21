# racmaas GPU identity gap — recorded finding

**Date:** 2026-10-21 · **Recorded during:** live qualification wiring for the
evaluation-card platform · **Status:** open, upstream (MAAS operators)

## Finding

While wiring live GPU-model qualification through the racmaas gateway
(`https://maas-rhdp.apps.maas.redhatworkshops.io/v1`), every Gaudi-served
model probed **omits the `system_fingerprint` field** from chat completion
responses:

| Model | `system_fingerprint` |
|---|---|
| `llama-scout-17b` | absent |
| `qwen3-14b` | absent |
| `gpt-oss-120b` | absent |
| `qwen3-235b` | absent |
| `granite-3-2-8b-instruct-cpu` | `vllm-0.23.0-417872cc` ✓ |
| `granite-2b-cpu`, `granite-4-0-h-tiny-cpu`, `llama-31-70b-cpu`, `qwen25-3b-cpu`, `phi3-mini-cpu`, `granite-3-2-8b-instruct` | absent |

## Why it matters

The fabric's proxy adapter binds candidate identity to the served
`system_fingerprint` exactly as pinned in the frozen profile. A response
without a fingerprint cannot prove which backend served it, so every GPU
model on racmaas is currently **unqualifiable through the governed path** —
the qualification refuses rather than recording an unverifiable identity.
This is the identity binding working as designed; the gap is on the serving
side.

## Requested upstream fix

Enable `system_fingerprint` reporting (a standard vLLM/OpenAI-compatible
field; the granite-cpu backend already reports it) on the Gaudi backends
serving racmaas, including the `rhgaudi3s2` target referenced by integration
constraints.

## Interim

- Live proxy qualification through racmaas is limited to
  `granite-3-2-8b-instruct-cpu` (fingerprint verified against the historical
  pin `vllm-0.23.0-417872cc`, unchanged).
- GPU-model evidence waits on the upstream fix; no workaround is acceptable
  that weakens the identity binding.

Access method recorded from the StarGate deployment (the production
consumer of racmaas): base URL above, OpenAI-compatible chat completions,
gateway API key held runtime-only, TLS verifies with the public chain
(StarGate's `SSL_VERIFY=false` is unnecessary).
