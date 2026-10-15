"""Versioned freeze and evaluation of explicit source alignment."""
import clause_evidence_alignment
from scripts import run_clause_evidence_v3 as runner

SOURCES = runner.SOURCES + ['scripts/run_clause_evidence_v5.py',
    'docs/clause-evidence-protocol-v5.md', 'tests/test_clause_evidence_v5.py',
    'evidence/clause-evidence-v4/probe-results/trials.jsonl',
    'evidence/clause-evidence-v4/qualification-results/trials.jsonl']

if __name__ == '__main__':
    raise SystemExit(runner.main(implementation=clause_evidence_alignment, source_names=SOURCES))
