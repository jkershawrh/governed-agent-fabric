import hashlib
import json
from pathlib import Path
import sys

repo = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(repo))
from workload_pipeline import digest, sources

root = repo/'evidence/local-benchmark-v2'
freeze = json.loads((root/'pre-run-freeze.json').read_text())
assert sources() == freeze['source_sha256_by_file']
assert hashlib.sha256((repo/'docs/local-benchmark-protocol-v2.md').read_bytes()).hexdigest() == freeze['protocol_sha256']
old_cases = json.loads((repo/'contracts/local-cuad-cases-v1.json').read_text())
new_cases = json.loads((repo/'contracts/local-cuad-cases-v2.json').read_text())
old_documents = {c['reference_provenance']['source_document'] for c in old_cases['cases']}
new_documents = {c['reference_provenance']['source_document'] for c in new_cases['cases']}
assert not old_documents & new_documents
assert set(new_cases['selection']['excluded_documents']) == old_documents
assert digest(new_cases['cases']) == freeze['confirmation_cases_sha256']
summary = {'scope': 'Public benchmark development and previously unused-contract confirmation; no operational holdout, scale, business value or learning-transfer qualification.',
           'prior_contract_count': len(old_documents), 'confirmation_contract_count': len(new_documents),
           'source_contract_overlap': 0, 'stages': {}, 'authorizes_execution': False}
all_rows = []
for stage, expected_count in [('development', 96), ('confirmation', 64)]:
    bundle = json.loads((root/(stage+'-frozen.json')).read_text())
    assert bundle == json.loads((root/stage/'frozen-bundle.json').read_text())
    report = json.loads((root/stage/'report.json').read_text())
    rows = [json.loads(x) for x in (root/stage/'trials.jsonl').read_text().splitlines()]
    assert rows == report['trials']
    assert report['source_sha256_by_file'] == sources()
    assert report['plan_sha256'] == bundle['plan_sha256'] == digest(bundle['plan'])
    planned = {(w['id'], c['id'], case['id'], t+1): case
               for w in bundle['plan']['workloads'] for c in w['candidates'] for case in w['cases']
               for t in range(w['budgets']['trials'])}
    actual = [(r['workload_id'], r['candidate_id'], r['case_id'], r['trial']) for r in rows]
    assert len(actual) == len(set(actual)) == len(planned) == expected_count
    assert set(actual) == set(planned)
    stats = {}
    for row, key in zip(rows, actual):
        case = planned[key]
        stat = stats.setdefault(row['candidate_id'], {'planned': 0, 'correct': 0, 'false_positive': 0, 'false_negative': 0,
            'mechanical_errors': 0, 'model_calls': 0, 'elapsed_seconds': 0, 'max_reported_prompt_tokens': 0, 'categories': {}})
        expected = case['reference']['relevant']
        answer = row.get('output')
        valid = isinstance(answer, dict) and set(answer) == {'relevant'} and type(answer['relevant']) is bool
        correct = valid and answer['relevant'] == expected and row['outcome'] == 'completed'
        assert row['quality'] == ('GREEN' if valid and answer['relevant'] == expected else 'RED')
        stat['planned'] += 1
        stat['correct'] += int(correct)
        stat['false_positive'] += int(valid and answer['relevant'] and not expected)
        stat['false_negative'] += int(valid and not answer['relevant'] and expected)
        stat['mechanical_errors'] += int(row['outcome'] != 'completed')
        stat['model_calls'] += row.get('model_calls', 0)
        stat['elapsed_seconds'] += row['local_elapsed_seconds']
        tokens = row.get('runtime_metrics', {}).get('prompt_eval_count', 0)
        stat['max_reported_prompt_tokens'] = max(stat['max_reported_prompt_tokens'], tokens or 0)
        category = stat['categories'].setdefault(case['input']['category'], {'planned': 0, 'correct': 0})
        category['planned'] += 1
        category['correct'] += int(correct)
    for stat in stats.values():
        stat['elapsed_seconds'] = round(stat['elapsed_seconds'], 6)
        stat['all_correct_quality'] = 'GREEN' if stat['correct'] == stat['planned'] else 'RED'
    assert report['authorizes_execution'] is False
    assert all(c['eligible'] is False for c in report['cells'])
    summary['stages'][stage] = {'decisions': len(rows), 'models': stats, 'overall': report['color']}
    all_rows.extend(rows)
summary['model_calls'] = sum(r.get('model_calls', 0) for r in all_rows)
summary['model_attempts'] = sum(r.get('model_calls_attempted', 0) for r in all_rows)
summary['retained_decisions'] = len(all_rows)
summary['automatic_retries'] = sum(r['automatic_retries'] for r in all_rows)
summary['artifact_sha256_by_file'] = {
    str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
    for p in sorted(root.rglob('*')) if p.is_file() and p.name != 'summary.json'}
with (root/'summary.json').open('x') as out:
    json.dump(summary, out, indent=2)
    out.write('\n')
print(json.dumps({k: v for k, v in summary.items() if k != 'artifact_sha256_by_file'}, indent=2))
