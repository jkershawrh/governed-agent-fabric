# Bounded worker observation: prospective failure reporting checks

The [protocol](../../docs/clause-transport-observation-v1.md) was declared after the v9 failure and before implementation. `initial-*` retains that protocol, tests and a scaffold forwarding the existing worker behavior. `component-red.*` records eleven assertion failures, including loss of nonzero-worker diagnostics, absent request phases, uncertain-delivery reporting and the new parent/child receipt contract. There were no missing-module errors.

`component-green.*` records fourteen final checks passing, including three further transport, successful-result integrity and real subprocess input-refusal controls. `full-suite.*` records all 458 repository tests passing with unchanged bound sources. These are offline checks with stubbed transport, except for an actual worker subprocess rejecting extra input before any network request. No live inference was made through this component.

The worker uses the unchanged v9 prompt and v7 checker. The new parent preserves validated, fixed-field diagnostics from nonzero worker exits and enforces one forty-second invocation with no retry. Untrusted stdout/stderr and arbitrary exception details are discarded. A timeout records indeterminate delivery even when a partial phase prefix survives. A received response is distinguished from a verified successful completion.

The component is optional and remains outside the frozen v8/v9 runners and core pipeline. `validation-matrix.json` records engineering scope, original-source preservation and still-unresolved live quality. This repair improves future observability; it cannot identify the historical service failure, regrade the partial experiment, qualify a capability or unlock production access.
