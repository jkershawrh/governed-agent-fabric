# Legacy preparation source-byte integrity

Protocol declared before the fix: the original `public_benchmark.prepare` must parse exactly the bytes whose archive digest it checked. A controlled test replaces the source path immediately after the verified read with a different valid archive. The selected case and source-member hashes must remain those of the verified bytes. A mismatch is a required integrity failure, not an allowed data refresh.

Retain the failing test, baseline revision, unchanged test-source digest and subsequent GREEN. Then regenerate the original 24-case and 16-case bundles with their original parameters and reproduce the new two 40-case cohorts without changing any selection rule. Require exact case-hash equality with all four retained bundles and exact equality of the 80-case review packet. Any difference stops this change for investigation; do not replace a frozen sample or silently revise its labels.

The fix is confined to archive parsing. It changes no task, sampling, annotation, quality threshold, model profile, verifier or execution authority. There are zero inference calls. This repair does not prove that a replacement occurred during an earlier run or establish semantic reference validity.

Retain results in `evidence/legacy-preparation-bytes-v1/`. Earlier snapshots remain reproducible at their recorded source revisions. In particular, the 80-case preparation freeze corresponds to commit `e6d249597e2abf5e5d351246566e4126c957c65c`; its original source hashes must not be rewritten after this helper changes. The new reproduction record must identify its own exact source hashes and retain AMBER semantic references.
