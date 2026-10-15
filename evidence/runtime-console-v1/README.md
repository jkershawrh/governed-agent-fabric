# Scoped runtime console observation

`observation.json` records a read-only observation through the existing authenticated external Chrome console during the frozen public confirmation run. The pilot pod was running with one ready container, zero restarts and the expected pinned image. Its pod-list row showed 11,217.4 MiB memory and 0.618 CPU cores. A later scoped CPU query displayed 0.5209049499443974 cores, with CPU request and limit both 4.

These are locally transcribed visible values at different UI refreshes, not one atomic observation or a downloaded monitoring series. The private transcription is bound by SHA-256; it is not a raw API response or independent attestation. The backend sample timestamp and recording-rule aggregation window were not established. A 30-minute chart setting does not mean thirty minutes of samples were retained. Readiness, observed utilization and resource limits do not prove free inference slots, exclusive capacity, per-request resource use, physical CPU identity, recovery or business value.

The visible CPU-query menu offered CSV export. That action was attempted once; the download event timed out and no newly created CSV was found. Inspecting the browser's download-status page was then blocked by its URL policy. Export remains unverified; no browser-policy workaround was used. The original console view was restored. No deployment, cluster configuration, credentials or workload state changed.

The separate CLI sign-in remains pending. This observation demonstrates that scoped pod resource measurements are visible through the existing console and can inform a future measurement protocol; it does not close the scale gate or alter any confirmation threshold.
