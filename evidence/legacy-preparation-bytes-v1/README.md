# Legacy archive parsing repair

The [preregistered check](../../docs/legacy-preparation-byte-integrity.md) found an actual source-integrity failure: replacing the archive path after digest verification changed the selected case bytes. The reader now parses the verified in-memory bytes, closing that gap without changing sampling or labels.

The complete suite passes **269 tests**. Reproduction confirms exact equality for the original 24 cases, the subsequent 16 cases, both new 40-case cohorts and the combined 80-case review packet. There were zero model calls. Semantic references remain AMBER, and historical model scores and all authority boundaries remain unchanged. This does not assert that any earlier real-data run suffered file replacement.

- `red.json`, `red.txt`: actual controlled-replacement failure, baseline commit, command and source/test/protocol digests. Baseline source is retained at `e6d249597e2abf5e5d351246566e4126c957c65c`.
- `green.json`, `green.txt`: full 269-test result, unchanged RED test/protocol digests and exact final source bindings.
- `reproduction-freeze.json`: source bindings recorded before reproducing all four cohorts.
- `reproduction.json`: 120 exact case matches, unchanged fresh cohorts and review packet, and explicit AMBER reference integrity.
- `manifest.json`: retained-artifact hashes and verification result.

Earlier freezes keep their original source hashes. Use their recorded revision to reproduce historical source-bound plans, or create an explicitly new freeze for current code. Digests establish content identity, not semantic truth, reviewer independence or execution permission.
