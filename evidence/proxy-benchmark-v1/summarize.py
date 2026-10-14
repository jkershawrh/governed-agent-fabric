"""Audit retained decisions; run at the source revision used by this experiment."""
import hashlib
import json
from pathlib import Path
import statistics
import sys

repo = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(repo))
from workload_pipeline import digest, sources

root = repo/'evidence/proxy-benchmark-v1'
frozen = json.loads((root/'pre-run-freeze.json').read_text())
bundle = json.loads((root/'frozen.json').read_text())
report = json.loads((root/'run/report.json').read_text())
rows = [json.loads(line) for line in (root/'run/trials.jsonl').read_text().splitlines()]
assert report['trials'] == rows
assert bundle == json.loads((root/'run/frozen-bundle.json').read_text())
assert frozen['source_sha256_by_file'] == bundle['source_sha256_by_file'] == report['source_sha256_by_file'] == sources()
assert frozen['plan_sha256'] == bundle['plan_sha256'] == report['plan_sha256'] == digest(bundle['plan'])
assert frozen['protocol_sha256'] == hashlib.sha256((repo/'docs/proxy-benchmark-protocol-v1.md').read_bytes()).hexdigest()
assert frozen['manifest_file_sha256'] == hashlib.sha256((repo/'contracts/proxy-cuad-suite-v1.json').read_bytes()).hexdigest()
planned = {(w['id'], c['id'], case['id'], repeat+1): case
    for w in bundle['plan']['workloads'] for c in w['candidates'] for case in w['cases']
    for repeat in range(w['budgets']['trials'])}
keys = [(r['workload_id'], r['candidate_id'], r['case_id'], r['trial']) for r in rows]
assert len(keys) == len(set(keys)) == len(planned) == 80 and set(keys) == set(planned)
assert report['authorizes_execution'] is False and all(c['eligible'] is False for c in report['cells'])
summary = {'scope': 'Same 40 exposed public CUAD cases; reported proxy identity only. No physical CPU, operational, scale, value or learning-transfer qualification.',
    'model_calls': report['new_model_calls'], 'model_attempts': report['model_calls_attempted'],
    'preflight_model_calls': 1, 'retained_decisions': len(rows),
    'automatic_retries': sum(r['automatic_retries'] for r in rows),
    'cohorts': {}, 'mistakes': [], 'authorizes_execution': False}
review = json.loads((root/'reference-review-post-run.json').read_text())
summary['reference_integrity'] = review['reference_integrity']
summary['interpretation'] = 'Scores measure agreement with frozen derived references. Post-run source review found a suspected annotation-location/task mismatch; independent adjudication is outstanding. No retrospective regrading.'
for row, key in zip(rows, keys):
    case = planned[key]
    cohort = row['workload_id'].rsplit('-', 1)[-1]
    stat = summary['cohorts'].setdefault(cohort, {}).setdefault(row['candidate_id'], {
        'planned': 0, 'correct': 0, 'false_positive': 0, 'false_negative': 0,
        'mechanical_errors': 0, 'model_calls': 0, 'worker_elapsed_seconds': [],
        'reported_prompt_tokens': 0, 'reported_completion_tokens': 0,
        'usage_missing_trials': 0, 'categories': {}})
    answer = row.get('output')
    valid = isinstance(answer, dict) and set(answer) == {'relevant'} and type(answer['relevant']) is bool
    expected = case['reference']['relevant']
    correct = valid and answer['relevant'] == expected and row['outcome'] == 'completed'
    if row['outcome'] == 'completed':
        assert row['quality'] == ('GREEN' if correct else 'RED')
    stat['planned'] += 1
    stat['correct'] += int(correct)
    stat['false_positive'] += int(valid and answer['relevant'] and not expected)
    stat['false_negative'] += int(valid and not answer['relevant'] and expected)
    stat['mechanical_errors'] += int(row['outcome'] != 'completed')
    stat['model_calls'] += row.get('model_calls', 0)
    stat['worker_elapsed_seconds'].append(row['local_elapsed_seconds'])
    usage = row.get('usage', {})
    if row.get('model_calls_attempted'):
        if any(usage.get(k) is None for k in ('prompt_tokens', 'completion_tokens')):
            stat['usage_missing_trials'] += 1
        stat['reported_prompt_tokens'] += usage.get('prompt_tokens') or 0
        stat['reported_completion_tokens'] += usage.get('completion_tokens') or 0
    category = stat['categories'].setdefault(case['input']['category'], {'planned': 0, 'correct': 0})
    category['planned'] += 1
    category['correct'] += int(correct)
    if not correct:
        summary['mistakes'].append({'cohort': cohort, 'category': case['input']['category'],
            'candidate': row['candidate_id'], 'case_id': case['id'], 'expected': expected,
            'answer': answer, 'outcome': row['outcome']})
for cohort in summary['cohorts'].values():
    for stat in cohort.values():
        elapsed = stat.pop('worker_elapsed_seconds')
        stat['worker_seconds'] = {'total': round(sum(elapsed), 6),
            'median': statistics.median(elapsed), 'max': max(elapsed)}
        stat['quality'] = 'GREEN' if stat['correct'] == stat['planned'] else 'RED'
        for category in stat['categories'].values():
            category['quality'] = 'GREEN' if category['correct'] == category['planned'] else 'RED'
summary['reported_models'] = sorted({r['reported_model'] for r in rows if 'reported_model' in r})
summary['reported_system_fingerprints'] = sorted({r['reported_system_fingerprint'] for r in rows if 'reported_system_fingerprint' in r})
summary['artifact_sha256_by_file'] = {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
    for p in sorted(root.rglob('*')) if p.is_file() and p.name != 'summary.json'}
with (root/'summary.json').open('x') as stream:
    json.dump(summary, stream, indent=2)
    stream.write('\n')
print(json.dumps({k: v for k, v in summary.items() if k != 'artifact_sha256_by_file'}, indent=2))
