"""Reproduce the fixed 120-case independent model-review intake; no inference."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

import public_benchmark as benchmark
import reference_review

ROOT = Path(__file__).resolve().parents[1]
RAW_SHA256 = '475784d266ee73a6da35a8f0648ccbedd12c9666791bf7cf6184781f3affd457'
PACKETS = ['evidence/reference-audit-v1/audit/review-packet.json',
           'evidence/fresh-reference-v1/prepared/review-packet.json']
COHORTS = {'legacy24': 'contracts/local-cuad-cases-v1.json',
           'legacy16': 'contracts/local-cuad-cases-v2.json',
           'qualification40': 'evidence/fresh-reference-v1/prepared/qualification-candidates.json',
           'confirmation40': 'evidence/fresh-reference-v1/prepared/confirmation-candidates.json'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--submission', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    if args.output_dir.exists():
        raise FileExistsError('Output already exists')
    raw_bytes = args.submission.read_bytes()
    if hashlib.sha256(raw_bytes).hexdigest() != RAW_SHA256:
        raise ValueError('Fixed reviewer submission changed')
    raw = json.loads(raw_bytes)
    if (raw['declarations']['no_labels_or_prior_judgments_accessed'] is not True
            or raw['declarations']['no_model_outputs_results_histories_full_contracts_or_external_sources_accessed'] is not True):
        raise ValueError('Review isolation not declared')
    packets, case_groups, inputs = [], {}, {}
    for index, name in enumerate(PACKETS):
        data = (ROOT/name).read_bytes()
        sha = hashlib.sha256(data).hexdigest()
        if raw['input_packets'][index]['raw_file_sha256'] != sha:
            raise ValueError('Reviewer packet byte binding changed')
        packets.append(json.loads(data)); inputs[name] = sha
    for group, name in COHORTS.items():
        data = (ROOT/name).read_bytes()
        bundle = json.loads(data)
        if benchmark.digest(bundle['cases']) != bundle['cases_sha256']:
            raise ValueError('Case bundle changed')
        case_groups[group] = bundle['cases']; inputs[name] = hashlib.sha256(data).hexdigest()
    normalized = {'schema_version': reference_review.REVIEW_VERSION,
        'raw_submission_sha256': RAW_SHA256,
        'completed_at': raw['reviewer_provenance']['review_completed_at_utc'],
        'reviewer': {'id': '/root/blinded_reference_review', 'method': 'model-based',
            'context': 'independent-context', 'prior_labels_accessed': False, 'candidate_results_accessed': False},
        'packet_sha256': [p['packet_sha256'] for p in packets], 'cases': raw['cases']}
    report = reference_review.assess([c for group in case_groups.values() for c in group], packets, normalized)
    by_id = {row['case_id']: row for row in report['cases']}
    groups = {}
    for group, cases in case_groups.items():
        rows = [by_id[c['id']] for c in cases]
        counts = Counter(row['disposition'] for row in rows)
        groups[group] = {'planned_cases': len(rows),
            'counts': {key: counts[key] for key in ('agreement', 'disputed', 'unresolved')},
            'needs_adjudication': [r['case_id'] for r in rows if r['disposition'] != 'agreement'],
            'reference_integrity': 'AMBER', 'candidate_calls': 0}
    summary = {'at': datetime.now(timezone.utc).isoformat(), 'raw_submission_sha256': RAW_SHA256,
        'report_sha256': benchmark.digest(report), 'input_file_sha256': inputs,
        'source_sha256': {name: hashlib.sha256((ROOT/name).read_bytes()).hexdigest()
                         for name in ('reference_review.py', 'scripts/intake_blinded_review_v1.py',
                                      'docs/reference-review-intake-v1.md')},
        'planned_cases': len(report['cases']), 'counts': report['counts'], 'cohorts': groups,
        'normalization_preserved_all_decisions': normalized['cases'] == raw['cases'],
        'new_candidate_inference_calls': 0, 'reference_integrity': 'AMBER', 'authorizes_execution': False}
    args.output_dir.mkdir(parents=True, exist_ok=False)
    (args.output_dir/'raw-review.json').write_bytes(raw_bytes)
    for name, content in [('normalized-review.json', normalized), ('intake-report.json', report),
                          ('summary.json', summary)]:
        (args.output_dir/name).write_text(json.dumps(content, indent=2)+'\n')
    print(json.dumps({key: summary[key] for key in ('planned_cases', 'counts', 'cohorts')}, indent=2))


if __name__ == '__main__': main()
