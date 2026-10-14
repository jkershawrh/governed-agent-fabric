# Isolated Granite 8B development comparison

The next candidate is RedHatAI Granite 3.1 8B Instruct W8A8, pinned to revision `06ec9a3aa99ae8825f3aa5b2f10d2da722adbc43`. Both weight shards are checked against upstream size and SHA-256 before serving. It uses the pinned Red Hat CPU serving image in `folsom-model-eval` on Oberon, with a separate model volume, provider key, MaaS model reference and subscription. This exact CPU configuration remains experimental; artifact catalog inclusion does not establish product validation.

The development provider requests eight CPU cores and 24 GiB memory, with a 32 GiB limit, one sequence and a 2,048-token context. Its volume is read-only during serving. Download egress is removed after verification. Provider ingress permits only the selected MaaS gateway pods. Frontend TLS is verified; backend transport is internal HTTP and remains an unqualified transport boundary.

The evaluation keeps the seed-29 finance, manufacturing and logistics clean/conflict cases, prompts, constructed references, one trial per case, 512 output tokens and 180-second trial budgets unchanged. Requests use governed MaaS access with short-lived owner/subscription-bound keys and revocation readback. Frozen bundles bind the profile, plan and adapter source. No training, RL, real business action or access to `rhoai-learning` is part of this run.

The 2B baseline recorded 1/6 exact passes. The 8B result is pending until actual trials finish; an operational server or passing access preflight cannot turn workload quality GREEN. The comparison also changes model generation and quantization, so it cannot isolate parameter count as the cause of any difference. Six synthetic cases cannot qualify broader industry use or long-task reliability.

The initial download attempt failed because the serving image inherited offline mode. Its logs and resources are retained. A separately named second fetch explicitly enabled network access; serving remains offline. RED and GREEN test logs record that repair and the new profile's case/prompt/budget parity checks. The local suite passes 187 tests.

The first authorized access preflight returned HTTP 500 because the new upstream credential used `key` while the MaaS adapter requires `api-key`. The failed preflight is retained. Only the new `gaf-granite8b-upstream` Secret was corrected; the serving Secret continues to use `key` as required by its own environment reference. Quality trials wait for the corrected access preflight.

The adapter credential contract also requires `inference.llm-d.ai/ipp-managed=true` for its filtered watcher to cache the Secret. This was missing during the first two access attempts. The new Secret now carries that label; the corrected preflight passed authorized model identity, missing/invalid/revoked denial, wrong-subscription denial and both revocation readbacks. No shared payload-processing deployment was changed. The credential descriptor and its regression test record the distinct serving and upstream field/label requirements.

## Qualification decision after this run

Model size is one candidate dimension, alongside model revision, quantization, runtime, resources, prompt procedure and workload contract. This frozen comparison measures the complete candidate profile. It does not qualify every CPU deployment or imply every larger model is adequate.

Before broadening eligibility, separate fact extraction from policy evaluation. Require named typed facts and explicit conflict/missing states, then use deterministic policy checks for decisions. Evaluate that procedure change as a separate candidate; preserve these original prompt results. Freeze new seeds and independently labeled operational cases before using their outputs to tune the procedure. Add missing/breach cases, adversarial notes, repeated trials, longer trajectories, cancellation/recovery and load/resource evidence. Keep each qualification scope separate in the rubric. VEF and other portfolio components can support later evidence workflows; no training or RL is introduced here.

## Recorded comparison

The isolated 8B candidate completed six model calls with **2/6 exact constructed-reference passes**. All server prompt-token counts matched the mounted tokenizer, all trial credentials were revoked and reconciled, and temporary evaluation resources were removed. Latency including key management was [12.765575, 18.582591] seconds. The comparison is recorded in [case-level evidence](../evidence/industry-live-granite8b-summary-seed29.json). The provider remains available in its isolated namespace; fetch egress is removed. Broad quality and long-task reliability are not qualified by this run.
