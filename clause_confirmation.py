"""Gated candidate-unused public confirmation; no change to the v5 candidate."""
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
from jsonschema import Draft202012Validator
import clause_decision as clause
import clause_evidence_alignment as candidate
import workload_pipeline as pipeline
from scripts import run_clause_evidence_v3 as development
from scripts import run_clause_evidence_v5 as selected_runner

ROOT = Path(__file__).resolve().parent
CLAIM_ROOT = ROOT.parent / '.clause-confirmation-claims'
PREPARED = 'evidence/fresh-reference-v1/prepared/'
COHORT_HASHES = {
    'confirmation': '2d0a4a569b3a3ab462db660c30306ae755d1aad945f93f4358b3c05a9d354f1b',
    'qualification': '3b35152cf1135d79872106a76458987ba5e7d0f0285cad6ab977ff37e8a7b43c',
}


def file_hash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def cases():
    prepared = {}
    for name, wanted in COHORT_HASHES.items():
        path = ROOT / (PREPARED + name + '-candidates.json')
        if file_hash(path) != wanted:
            raise ValueError('Prepared cohort changed')
        prepared[name] = json.loads(path.read_text())
    confirm, training = prepared['confirmation'], prepared['qualification']
    ids = {c['id'] for c in confirm['cases']}
    if (len(confirm['cases']) != 40 or len(ids) != 40
            or ids & {c['id'] for c in training['cases']}
            or {r['source_document'] for r in confirm['audit_rows']}
            & {r['source_document'] for r in training['audit_rows']}):
        raise ValueError('Confirmation cohort separation failed')
    adopted = clause.load_references()['cohorts']['confirmation40']
    if len(adopted) != 40 or {c['id'] for c in adopted} != ids:
        raise ValueError('Confirmation adoption changed')
    original = {c['id']: c for c in confirm['cases']}
    for row in adopted:
        before = original[row['id']]
        if row['input'] != before['input'] or row['origin'] != before['origin'] or row['origin'] != 'actual-exposed':
            raise ValueError('Confirmation source/exposure changed')
    return adopted


def bundles_for(profile):
    # Preserve original origin and split. Confirmation is an experiment role.
    return [pipeline.freeze(candidate.plan_for(case, profile)) for case in cases()]


def validate_bundles(bundles):
    if not isinstance(bundles, list) or len(bundles) != 40:
        raise ValueError('All forty confirmation cases are required')
    try:
        profile = bundles[0]['plan']['workloads'][1]['candidates'][0]['profile']
        wanted = bundles_for(profile)
    except (KeyError, IndexError, TypeError):
        raise ValueError('Invalid confirmation bundle') from None
    for got, expected in zip(bundles, wanted):
        if (got.get('schema_version') != pipeline.VERSION or got.get('plan') != expected['plan']
                or got.get('source_sha256_by_file') != pipeline.sources()
                or got.get('plan_sha256') != pipeline.digest(got.get('plan'))):
            raise ValueError('Confirmation source, plan, reference or profile changed')


def verify_development(local, freeze_path):
    local, freeze_path = Path(local), Path(freeze_path)
    frozen = json.loads(freeze_path.read_text())
    raw = (local / 'bundles.json').read_bytes()
    expected_sources = {n: file_hash(ROOT / n) for n in selected_runner.SOURCES}
    if (frozen.get('schema_version') != 'fabric.clause-evidence-freeze/v5'
            or frozen.get('source_sha256') != expected_sources
            or frozen.get('pipeline_sources') != pipeline.sources()
            or frozen.get('local_bundles_sha256') != hashlib.sha256(raw).hexdigest()):
        raise ValueError('Selected development source or frozen plans changed')
    phases = json.loads(raw)
    if set(phases) != {'probe', 'qualification'}:
        raise ValueError('Development phases changed')
    receipts, finished = {}, []
    for phase in ('probe', 'qualification'):
        summary, report = development.audit(local, phase, phases[phase], implementation=candidate)
        if not summary['stage_passed']:
            raise ValueError('Both complete live development stages must pass')
        receipts[phase] = {'summary_sha256': pipeline.digest(summary), 'report_sha256': pipeline.digest(report)}
        finished.extend(r['finished_at'] for r in report['trials'])
    profile = phases['qualification'][0]['plan']['workloads'][1]['candidates'][0]['profile']
    if frozen.get('runtime_profile_sha256') != pipeline.digest(profile):
        raise ValueError('Selected profile changed')
    return {'profile': profile, 'receipt': {'development_freeze_sha256': file_hash(freeze_path),
            'phases': receipts, 'last_finished_at': max(finished)}}


def verify_unused(root, case_ids):
    root = Path(root)
    files, claims, count, hits = [], [], 0, []
    for directory, subdirs, names in os.walk(root):
        subdirs[:] = sorted(n for n in subdirs if n not in {'.git', '.venv', 'node_modules', '__pycache__'})
        claim_names = [n for n in names if n == 'access-started.json'
                       or (Path(directory).name == '.clause-confirmation-claims' and n.endswith('.json'))]
        for name in sorted(claim_names):
            path = Path(directory) / name
            raw = path.read_bytes()
            access = json.loads(raw)
            claimed_ids = access.get('case_ids')
            if (access.get('schema_version') != 'fabric.confirmation-access-started/v1'
                    or access.get('cohort_consumed_for_fresh_selection') is not True
                    or not isinstance(claimed_ids, list) or not claimed_ids
                    or any(not isinstance(value, str) for value in claimed_ids)
                    or len(set(claimed_ids)) != len(claimed_ids)
                    or access.get('cases_sha256') != pipeline.digest(sorted(claimed_ids))):
                raise ValueError('Invalid candidate-access receipt; freshness cannot be established')
            if set(claimed_ids) & case_ids:
                raise ValueError('Confirmation cohort already claimed, including uncertain or zero-journal attempts')
            claims.append({'path': str(path.relative_to(root)), 'sha256': hashlib.sha256(raw).hexdigest()})
        if 'trials.jsonl' not in names:
            continue
        path = Path(directory) / 'trials.jsonl'
        raw = path.read_bytes()
        for line in raw.splitlines():
            row = json.loads(line)
            count += 1
            if row.get('case_id') in case_ids:
                hits.append(row['case_id'])
        files.append({'path': str(path.relative_to(root)), 'sha256': hashlib.sha256(raw).hexdigest()})
    if hits:
        raise ValueError('Confirmation cases already appear in retained trial journals')
    return {'at': datetime.now(timezone.utc).isoformat(), 'journal_files': len(files),
            'journal_rows': count, 'confirmation_id_occurrences': 0, 'files': files,
            'candidate_access_receipts': claims,
            'scope': 'Retained journals and access claims under the declared workspace only; duplicate/baseline rows are not unique model calls; training and unknown external exposure are not established'}


def claim_run(marker, freeze_sha256):
    marker = Path(marker)
    if marker.exists():
        raise FileExistsError('Run already claimed')
    ids = sorted(c['id'] for c in cases())
    case_hash = pipeline.digest(ids)
    record = {'schema_version': 'fabric.confirmation-access-started/v1',
              'at': datetime.now(timezone.utc).isoformat(), 'freeze_sha256': freeze_sha256,
              'case_ids': ids, 'cases_sha256': case_hash,
              'cohort_consumed_for_fresh_selection': True, 'planned_model_trials': 40,
              'automatic_retries': 0, 'authorizes_execution': False}
    CLAIM_ROOT.mkdir(mode=0o700, parents=True, exist_ok=True)
    # Shared claim closes the race between different run directories. If local
    # receipt creation fails, the shared claim still consumes the cohort.
    for path in (CLAIM_ROOT / (case_hash + '.json'), marker):
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, 'w') as stream:
            json.dump(record, stream, indent=2)
            stream.write('\n')
    return record


def _summarize(report, bundles):
    """Metrics for validated plans. Public audit first enforces the exact cohort."""
    expected, rows = {}, {}
    for bundle in bundles:
        for w in bundle['plan']['workloads']:
            key = (w['cases'][0]['id'], w['id'], w['candidates'][0]['id'])
            if key in expected:
                raise ValueError('Duplicate planned decision')
            expected[key] = w
    for row in report['trials']:
        key = (row['case_id'], row['workload_id'], row['candidate_id'])
        if key not in expected or key in rows:
            raise ValueError('Unknown or duplicate decision')
        w = expected[key]
        if (row['binding_sha256'] != pipeline.digest(development.binding(w))
                or row['trial'] != 1 or row['automatic_retries'] != 0):
            raise ValueError('Trial binding or retry count changed')
        if 'output' in row and row.get('output_sha256') != pipeline.digest(row['output']):
            raise ValueError('Output digest changed')
        if row['outcome'] == 'completed':
            if row['quality'] != ('GREEN' if row['output'] == w['cases'][0]['reference'] else 'RED'):
                raise ValueError('Frozen reference grade changed')
            if w['candidates'][0]['kind'] == 'live-model':
                profile = w['candidates'][0]['profile']
                if row.get('reported_model') != profile['model'] or row.get('reported_system_fingerprint') != profile['system_fingerprint']:
                    raise ValueError('Runtime identity changed')
                reconstructed = candidate.check(w['cases'][0]['input'], row['model_evidence'])
                for name, value in reconstructed.items():
                    if (row.get('output') if name == 'answer' else row.get(name)) != value:
                        raise ValueError('Source-alignment trace changed')
            elif row['output'] != clause.baseline(w['cases'][0]['input']):
                raise ValueError('Deterministic baseline output changed')
        rows[key] = row
    if (report['planned_cases'] != len(bundles) or report['planned_decisions'] != len(expected)
            or report['unrun_decisions'] != len(expected) - len(rows)):
        raise ValueError('Planned or unrun denominator changed')
    groups, details, mechanically_complete = {}, [], True
    for key, w in expected.items():
        row, case = rows.get(key), w['cases'][0]
        live = w['candidates'][0]['kind'] == 'live-model'
        complete = bool(row and row['outcome'] == 'completed'
            and type(row.get('local_elapsed_seconds')) in (int, float)
            and 0 <= row['local_elapsed_seconds'] <= 40
            and Draft202012Validator(clause.SCHEMA).is_valid(row.get('output')))
        if complete and live:
            usage = row.get('usage', {})
            values = [usage.get(k) for k in ('prompt_tokens', 'completion_tokens', 'total_tokens')]
            complete = all(type(v) is int and v >= 0 for v in values)
            complete = complete and 1 <= values[2] <= 4096 and values[0] + values[1] == values[2] and values[1] <= 128
            complete = complete and row.get('model_calls') == 1 and row.get('model_calls_attempted') == 1
        mechanically_complete = mechanically_complete and complete
        correct = bool(complete and row['output'] == case['reference'])
        raw_correct = bool(complete and (row['raw_model_answer'] if live else row['output']) == case['reference'])
        review = correct and row['output']['decision'] == 'needs_review'
        disposition = ('correct_review_request' if review else 'accepted_completion' if correct else
            'unrun' if row is None else 'mechanical_failure' if not complete else
            'unnecessary_review' if row['output']['decision'] == 'needs_review' else 'unsupported_decision')
        group = groups.setdefault(w['id'], {'planned': 0, 'final_correct': 0, 'raw_correct': 0,
            'accepted_completions': 0, 'correct_review_requests': 0, 'guard_interventions': 0, 'outcomes': Counter()})
        group['planned'] += 1
        group['final_correct'] += int(correct)
        group['raw_correct'] += int(raw_correct)
        group['accepted_completions'] += int(correct and not review)
        group['correct_review_requests'] += int(review)
        group['guard_interventions'] += int(bool(row and row.get('evidence_check', {}).get('intervened')))
        group['outcomes'][disposition] += 1
        details.append({'case_id': case['id'], 'workload_id': w['id'], 'reference': case['reference'],
            'output': row.get('output') if row else None, 'raw_model_answer': row.get('raw_model_answer') if row else None,
            'check_status': row.get('evidence_check', {}).get('status') if row else None, 'disposition': disposition})
    live_rows = [r for r in report['trials'] if r.get('model_calls_attempted')]
    gaps = [(datetime.fromisoformat(b['started_at']) - datetime.fromisoformat(a['finished_at'])).total_seconds()
            for a, b in zip(live_rows, live_rows[1:])]
    if any(g < 31 for g in gaps):
        raise ValueError('Pacing violation')
    passed = (mechanically_complete and report['stop_reason'] is None
              and report['visited_cases'] == len(bundles)
              and groups['model-v5']['final_correct'] == len(bundles))
    return {'schema_version': 'fabric.public-clause-confirmation/v1', 'phase': 'confirmation',
        'unique_cases': len(bundles), 'planned_decisions': len(expected), 'recorded_decisions': len(rows),
        'unrun_decisions': len(expected) - len(rows), 'stop_reason': report['stop_reason'],
        'candidate_statistics': groups, 'case_diagnostics': details, 'stage_passed': passed,
        'minimum_gap_seconds': min(gaps) if gaps else None,
        'model_trials_attempted': len(live_rows), 'reported_completed_model_calls': sum(r.get('model_calls', 0) for r in live_rows),
        'eligible': False, 'authorizes_execution': False,
        'scope': 'Source-separated candidate-unused public confirmation under owner-adopted model-review references; training exposure unknown; no consumer, scale, value, transfer or production eligibility claim'}


def audit(local, bundles):
    validate_bundles(bundles)
    directory = Path(local) / 'run'
    report = json.loads((directory / 'report.json').read_text())
    if report['visited_cases'] != len(bundles) and report['stop_reason'] is None:
        raise ValueError('Confirmation is still active')
    journals = []
    for index, bundle in enumerate(bundles):
        path = directory / ('%02d' % (index + 1))
        if (path / 'trials.jsonl').exists():
            journals.extend(json.loads(line) for line in (path / 'trials.jsonl').read_text().splitlines())
        if (path / 'frozen-bundle.json').exists() and json.loads((path / 'frozen-bundle.json').read_text()) != bundle:
            raise ValueError('Retained confirmation bundle changed')
    if journals != report['trials']:
        raise ValueError('Confirmation journal mismatch')
    return _summarize(report, bundles), report
