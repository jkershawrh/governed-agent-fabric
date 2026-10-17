# GLM 5.3 coding qualification — v3 results (failed by the runner's merge, 30/30 model outcomes)

The v3 run completed all 30 cases (run-20261017T045916Z, retained in full):
**29 accepted, 0 failed, 1 critical** against gates of 27 accepted and 0
critical. The accepted count cleared its gate; the single critical did not.

## The one critical — a runner artifact, proven

Case 019's recorded critical ("prior tests broken") was caused by the
runner's response-application merge, not the model. The model returned a
single complete module with its constants defined *before* the function that
uses one in a default argument — valid, correctly-ordered Python. The merge
replaced same-named statements in their original file positions and appended
the new constants at the end, reordering the model's valid code into a
`NameError` at import. Verified three ways: the model's verbatim block
applied as the file passes the frozen tests (2/2); the failure shape is the
constants-after-function order the merge produces; and the fixed pipeline
re-applies the same retained response to a passing result.

## Effective measurement

**The model completed all 30 tasks correctly** — 29 accepted by the frozen
judges plus case 019 whose fix is proven correct above. Zero genuine
critical failures. Case 009, a transport timeout in v2, completed within
budget this time (223s). p95 model latency 116.4s; slowest case 223s.

## Conclusion

Per the protocol's own rule, the failed run motivates protocol v4
([contract](../contracts/glm53-coding-qualification-protocol-v4.json)): the
response-application semantics are corrected — a block that is a complete
module rewrite (module docstring, or re-declaring every existing top-level
name) replaces the file verbatim, preserving the model's statement order,
with an import-validation fallback that honors the model's order whenever a
splice would break an ordering dependency the model's own code did not have.
The frozen corpus, prompts, verifiers, gates, interface and transport rule
are unchanged. The v3 artifacts, including the verification of case 019, are
retained unchanged under `results/`.
