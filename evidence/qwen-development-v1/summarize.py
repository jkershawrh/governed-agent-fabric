"""Audit the completed frozen comparison without changing references or scores."""
import argparse
from collections import Counter
from datetime import datetime
import hashlib
import json
import math
from pathlib import Path
import statistics
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from public_benchmark import digest
from workload_pipeline import sources


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--local-dir', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    evidence = ROOT/'evidence/qwen-development-v1'
    frozen = json.loads((evidence/'pre-run-freeze.json').read_text())
    raw_bundles = (args.local_dir/'bundles.json').read_bytes()
    assert hashlib.sha256(raw_bundles).hexdigest() == frozen['local_bundles_sha256']
    assert sources() == frozen['pipeline_sources']
    for name, sha in frozen['source_sha256'].items():
        assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest() == sha, name
    bundles = json.loads(raw_bundles)
    report = json.loads((args.local_dir/'run/report.json').read_text())
    assert report['planned_cases'] == len(bundles) == 40
    assert report['visited_cases'] == 40 or report['stop_reason'] is not None, 'Run still active'
    assert report['planned_decisions'] == 80
    assert report['unrun_decisions'] == 80-len(report['trials'])
    cases = [b['plan']['workloads'][0]['cases'][0] for b in bundles]
    assert [c['id'] for c in cases] == frozen['planned_case_ids']
    assert digest(cases) == frozen['cases_sha256']
    expected = {}
    journals = []
    for index, bundle in enumerate(bundles):
        assert bundle['source_sha256_by_file'] == sources()
        assert digest(bundle['plan']) == bundle['plan_sha256']
        for w in bundle['plan']['workloads']:
            c, candidate = w['cases'][0], w['candidates'][0]
            expected[(c['id'], w['id'], candidate['id'])] = (c, candidate, w)
        path = args.local_dir/'run'/('%02d' % (index+1))
        if (path/'trials.jsonl').is_file():
            journals.extend(json.loads(line) for line in (path/'trials.jsonl').read_text().splitlines())
        if (path/'frozen-bundle.json').is_file():
            assert json.loads((path/'frozen-bundle.json').read_text()) == bundle
    assert journals == report['trials'], 'Aggregate differs from retained journals'
    rows = {}
    for row in report['trials']:
        key = (row['case_id'], row['workload_id'], row['candidate_id'])
        assert key in expected and key not in rows and row['trial'] == 1
        c, candidate, w = expected[key]
        binding = {'workload_id': w['id'], 'procedure_revision': w['procedure_revision'],
            'candidate_profile_sha256': digest(candidate['profile']), 'cases_sha256': digest(w['cases']),
            'schema_sha256': digest(w['output_schema']), 'budgets': w['budgets'], 'split': 'development'}
        assert row['binding_sha256'] == digest(binding)
        if 'output' in row:
            assert row['output_sha256'] == digest(row['output'])
        assert row['automatic_retries'] == 0
        if row['outcome'] == 'completed':
            assert row['quality'] == ('GREEN' if row['output'] == c['reference'] else 'RED')
            if w['adapter'] == 'litellm-proxy':
                assert row['reported_model'] == frozen['profile']['model']
                assert row['reported_system_fingerprint'] == frozen['profile']['system_fingerprint']
        rows[key] = row
    raw_review = json.loads((ROOT/'evidence/blinded-reference-review-v1/intake/raw-review.json').read_text())
    review = {r['case_id']: r for r in raw_review['cases']}
    for c in cases:
        assert digest(c['input']) == review[c['id']]['input_sha256']
    summary = {'scope': 'Original forty exposed development cases. No new reference adoption or historical regrading.',
        'planned_model_calls': 40, 'planned_baseline_decisions': 40,
        'recorded_decisions': len(rows), 'unrun_decisions': report['unrun_decisions'],
        'stop_reason': report['stop_reason'], 'automatic_retries': 0,
        'reference_integrity': 'AMBER', 'eligible': False, 'authorizes_execution': False,
        'cohorts': {}, 'case_diagnostics': [], 'candidate_statistics': {}}
    for key, (case, candidate, w) in expected.items():
        row = rows.get(key)
        ref = review[case['id']]
        complete = row is not None and row['outcome'] == 'completed'
        original_match = complete and row['output'] == case['reference']
        review_match = (complete and ref['status'] == 'resolved'
                        and row['output']['relevant'] is ref['relevant'])
        disposition = ('unrun' if row is None else 'mechanical_failure' if not complete
                       else 'unresolved_reference' if ref['status'] == 'unresolved'
                       else 'resolved_match' if review_match else 'resolved_mismatch')
        cohort = 'original24' if case['id'] in frozen['planned_case_ids'][:24] else 'additional16'
        group = summary['cohorts'].setdefault(cohort, {}).setdefault(candidate['id'],
            {'planned': 0, 'annotation_matches': 0, 'annotation_mismatches': 0,
             'review_diagnostic': Counter(), 'categories': {}})
        group['planned'] += 1
        group['annotation_matches'] += int(original_match)
        group['annotation_mismatches'] += int(complete and not original_match)
        group['review_diagnostic'][disposition] += 1
        category = group['categories'].setdefault(case['input']['category'],
            {'planned': 0, 'annotation_matches': 0, 'review_diagnostic': Counter()})
        category['planned'] += 1; category['annotation_matches'] += int(original_match)
        category['review_diagnostic'][disposition] += 1
        summary['case_diagnostics'].append({'case_id': case['id'], 'candidate_id': candidate['id'],
            'category': case['input']['category'], 'cohort': cohort,
            'provisional_reference': case['reference'], 'review_status': ref['status'],
            'review_relevant': ref['relevant'], 'output': row.get('output') if row else None,
            'outcome': row['outcome'] if row else 'unrun', 'review_diagnostic': disposition,
            'annotation_match': bool(original_match)})
    for candidate_id in ('lexical-v1', 'qwen3-cpu-development-v1'):
        candidate_rows = [r for r in rows.values() if r['candidate_id'] == candidate_id]
        complete = [r for r in candidate_rows if r['outcome'] == 'completed']
        elapsed = sorted(r['local_elapsed_seconds'] for r in complete)
        diagnostics = [r for r in summary['case_diagnostics'] if r['candidate_id'] == candidate_id]
        summary['candidate_statistics'][candidate_id] = {
            'planned_cases': 40, 'recorded_cases': len(candidate_rows), 'completed_cases': len(complete),
            'annotation_matches': sum(r['annotation_match'] for r in diagnostics),
            'review_diagnostic': dict(Counter(r['review_diagnostic'] for r in diagnostics)),
            'model_attempts': sum(r.get('model_calls_attempted', 0) for r in candidate_rows),
            'completed_model_calls': sum(r.get('model_calls', 0) for r in candidate_rows),
            'completed_serial_worker_seconds': {'total': sum(elapsed), 'median': statistics.median(elapsed),
                'p95_nearest_rank': elapsed[math.ceil(.95*len(elapsed))-1], 'maximum': max(elapsed)} if elapsed else None,
            'reported_prompt_tokens': sum((r.get('usage') or {}).get('prompt_tokens') or 0 for r in candidate_rows),
            'reported_completion_tokens': sum((r.get('usage') or {}).get('completion_tokens') or 0 for r in candidate_rows)}
    live = [r for r in rows.values() if r.get('model_calls_attempted')]
    qwen = summary['candidate_statistics']['qwen3-cpu-development-v1']
    decisions = qwen['review_diagnostic']
    supported = (qwen['completed_cases'] == 40 and decisions.get('resolved_match', 0) == 38
                 and decisions.get('unresolved_reference', 0) == 2 and report['stop_reason'] is None)
    summary['development_hypothesis'] = {
        'supported': supported,
        'scope': 'Forty mechanically completed requests and agreement with all 38 resolved model-review judgments; two references unresolved. Not fresh or all-case semantic qualification.'}
    usage = [r.get('usage', {}).get('total_tokens') for r in live]
    summary['reported_usage_boundary'] = {
        'missing_total_usage_trials': sum(value is None for value in usage),
        'maximum_trial_total_tokens': max((value for value in usage if value is not None), default=None),
        'all_reported_totals_within_configured_context': all(value is not None and value <= 4096 for value in usage),
        'scope': 'These calls only; other clients and actual resource use unmeasured.'}
    gaps = [(datetime.fromisoformat(b['started_at'])-datetime.fromisoformat(a['finished_at'])).total_seconds()
            for a, b in zip(live, live[1:])]
    summary['observed_pacing'] = {'model_trials': len(live), 'minimum_gap_seconds': min(gaps) if gaps else None,
                                  'all_observed_gaps_at_least_31_seconds': all(g >= 31 for g in gaps)}
    summary['identity'] = frozen['profile']
    summary['freeze_sha256'] = hashlib.sha256((evidence/'pre-run-freeze.json').read_bytes()).hexdigest()
    summary['retained_local_report_sha256'] = hashlib.sha256((args.local_dir/'run/report.json').read_bytes()).hexdigest()
    assert sum(v['planned'] for group in summary['cohorts'].values() for v in group.values()) == 80
    assert len(summary['case_diagnostics']) == 80
    args.output_dir.mkdir(parents=True, exist_ok=False)
    (args.output_dir/'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    # Trials contain outputs and opaque bindings, not destination-bearing frozen profiles.
    (args.output_dir/'trials.jsonl').write_text(''.join(json.dumps(r, sort_keys=True)+'\n' for r in report['trials']))
    print(json.dumps({k: summary[k] for k in ('recorded_decisions', 'stop_reason', 'candidate_statistics', 'observed_pacing')}, indent=2))


if __name__ == '__main__': main()
