"""Separate freeze for source-context v4; preserve the v3 experiment unchanged."""
import clause_evidence_context
from scripts import run_clause_evidence_v3 as runner

SOURCES=runner.SOURCES+['scripts/run_clause_evidence_v4.py','docs/clause-evidence-protocol-v4.md',
    'tests/test_clause_evidence_v4.py','evidence/clause-evidence-v3/probe-results/trials.jsonl']

if __name__=='__main__':
    raise SystemExit(runner.main(implementation=clause_evidence_context,source_names=SOURCES))
