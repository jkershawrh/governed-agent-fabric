# Raw capture provenance (read-only)

How the frozen construction inputs were captured from the `cascade-compression`
namespace on 2026-10-16 (all read-only; no cluster resource was created,
modified or deleted):

- `anchor-proposals-full-ls.txt` — full `ls -la /proposals/` listing of the
  anchor-proposals PVC (8,203 files: 398 taxonomy proposals and 8,201 gate
  reports, September 3 onward), captured by exec into a running
  anchor-pipeline pod. File names, sizes and timestamps only — no content.
- `anchor-catch-log.txt` — the anchor-pipeline catch record (which pod was
  caught, the latest proposed files at that moment).
- The proposal/report contents, state files, spools and endpoint snapshots
  used by the construction were captured to a temporary directory outside
  this repository and are bound by digest in `../source-freeze.json`:
  `cascade-{k8s,aap,knowledge,memory}.json` (state files, via `oc exec cat`),
  `classifier-evidence-{k8s,aap}.jsonl` (the frozen spools),
  `memory-digest.json`, `stats-*` / `health-*` (HTTP GET on the services'
  own `/stats` and `/health` endpoints), `racmaas-usage-*.json`, and the
  anchor files (`anchor-{aap,k8s}-{proposal,report,proposal-report}.json`
  via exec into running anchor-pipeline pods).

No credentials were retained; the temporary capture directory is deleted
after the freeze. The cluster token used for access exists only in the
session environment, never in any file in this repository.
