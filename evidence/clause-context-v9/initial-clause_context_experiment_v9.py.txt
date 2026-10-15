"""Paired, one-attempt development experiment; no production qualification."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import time

import clause_decision as clause
import clause_evidence_composition as checker
import proxy_inference as proxy
import workload_pipeline as pipeline

ROOT = Path(__file__).resolve().parent
CLAIM_ROOT = ROOT.parent/'.clause-decision-experiment-claims'
CASE_FILE = 'contracts/clause-decision-contrasts-v8.json'
CASE_SHA256 = '6238834e51bed58c1938c480bccc5ab7649719f381f9e8588c8d4b0e6c829734'
PREREQUISITE = 'evidence/clause-evidence-v7/replay-summary.json'
PREREQUISITE_SHA256 = '1663c0a8b2f66f5f5f5cc387babcf373bf44611abddf22080a988cd80e6b7df4'
PROCEDURES = {'control': 'public-clause-evidence-prompt-v3+composition-v7',
              'treatment': 'public-clause-renewal-policy-v8+composition-v7'}
IDENTITY_SCOPE = 'Reported alias and fingerprint only; weights and physical hardware unverified'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def encoded(value):
    return (json.dumps(value, indent=2)+'\n').encode()


def exclusive(path, raw):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, 'wb') as stream:
        stream.write(raw)


def validate_profile(profile):
    proxy.validate_profile(profile)
    require(profile['max_tokens'] == 128 and profile['timeout_seconds'] == 30, 'Experiment budgets changed')


def build_messages(data, arm):
    require(arm in PROCEDURES, 'Unknown experiment arm')
    messages = checker.build_messages(data)
    if arm == 'control' or data['category'] != 'Notice Period To Terminate Renewal':
        return messages
    messages[0]['content'] += (
        ' First identify the kind of term before extracting a notice duration. Ordinary termination of an '
        'indefinite agreement (effective until terminated), or termination at any time, is not renewal notice. '
        'If the excerpt contains only that ordinary termination provision, return irrelevant, with null evidence '
        'and fact. A duration and written notice alone do not establish renewal. Explicit periodic renewal, '
        'automatic extension or automatic continuation can establish the required relationship, including '
        'month-to-month continuation. Review the entire excerpt: ordinary termination does not erase a separate '
        'renewal-notice provision. Return needs_review when a potentially matching renewal-notice provision '
        'has missing defining information or unresolved timing. In particular, within N days of the conclusion '
        'of a term does not specify before versus after and requires review. Do not use needs_review merely '
        'because an ordinary termination clause is outside this category. Keep the three outcomes distinct.')
    examples = [
        ('The agreement remains in force until either party terminates it on sixteen days written notice.',
         {'decision': 'irrelevant', 'evidence': None, 'fact': None}),
        ('The agreement renews each year unless either party gives sixteen days prior written notice of non-renewal.',
         {'decision': 'relevant', 'evidence': 'sixteen days prior written notice of non-renewal', 'fact': 'sixteen days'}),
        ('To avoid automatic extension, notify the other party within four days of the end of the term.',
         {'decision': 'needs_review', 'evidence': 'within four days of the end of the term', 'fact': 'four days'})]
    inserted = []
    for excerpt, answer in examples:
        inserted.extend([{'role': 'user', 'content': json.dumps({'category': data['category'],
                         'definition': clause.b.DEFINITIONS[data['category']], 'excerpt': excerpt})},
                         {'role': 'assistant', 'content': json.dumps(answer)}])
    messages[-1:-1] = inserted
    return messages


def validate_result(data, profile, arm, result):
    require(isinstance(result, dict), 'Invalid worker result')
    expected = checker.check(data, result.get('model_evidence'))
    metadata = {'model_calls', 'reported_model', 'reported_system_fingerprint', 'usage',
                'http_elapsed_seconds', 'identity_scope', 'procedure_revision'}
    require(set(result) == set(expected) | metadata, 'Worker result contract changed')
    require(all(result[k] == v for k, v in expected.items()), 'Checker result cannot be reconstructed')
    require(type(result['model_calls']) is int and result['model_calls'] == 1
            and result['reported_model'] == profile['model']
            and result['reported_system_fingerprint'] == profile['system_fingerprint']
            and result['identity_scope'] == IDENTITY_SCOPE
            and result['procedure_revision'] == PROCEDURES[arm], 'Worker identity or procedure changed')
    usage = result['usage']
    require(isinstance(usage, dict) and set(usage) == {'prompt_tokens', 'completion_tokens', 'total_tokens'}, 'Missing usage')
    p, c, total = (usage[k] for k in ('prompt_tokens', 'completion_tokens', 'total_tokens'))
    require(all(type(v) is int and v >= 0 for v in (p, c, total)) and p+c == total
            and 1 <= total <= 4096 and c <= profile['max_tokens'], 'Token budget unverified or exceeded')
    elapsed = result['http_elapsed_seconds']
    require(type(elapsed) in (float, int) and math.isfinite(elapsed) and 0 <= elapsed <= 40, 'Invalid HTTP timing')


def complete(data, profile, arm):
    validate_profile(profile)
    messages = build_messages(data, arm)
    require(os.environ.get('FOLSOM_PROXY_INFERENCE_ENABLED') == '1', 'Live experiment not enabled')
    catalog = proxy.request(profile, '/models').get('data')
    require(isinstance(catalog, list) and all(isinstance(r, dict) for r in catalog)
            and sum(r.get('id') == profile['model'] for r in catalog) == 1, 'Model catalog identity failed')
    body = {'model': profile['model'], 'messages': messages, 'max_tokens': profile['max_tokens'],
            'temperature': 0, 'seed': 0, 'stream': False,
            'response_format': {'type': 'json_schema', 'json_schema': {
                'name': 'clause_relevance', 'strict': True, 'schema': checker.SCHEMA}}}
    started = time.monotonic()
    response = proxy.request(profile, '/chat/completions', body)
    elapsed = time.monotonic()-started
    require(response.get('model') == profile['model'] and response.get('system_fingerprint') == profile['system_fingerprint'],
            'Reported runtime identity changed')
    choices = response.get('choices')
    require(isinstance(choices, list) and len(choices) == 1 and isinstance(choices[0], dict)
            and choices[0].get('index') == 0 and choices[0].get('finish_reason') == 'stop', 'Completion or truncation failed')
    message = choices[0].get('message')
    require(isinstance(message, dict) and isinstance(message.get('content'), str), 'Missing response content')
    usage = response.get('usage')
    require(isinstance(usage, dict), 'Missing provider usage')
    result = checker.check(data, json.loads(message['content']))
    result.update(model_calls=1, reported_model=response['model'], reported_system_fingerprint=response['system_fingerprint'],
                  usage={k: usage.get(k) for k in ('prompt_tokens', 'completion_tokens', 'total_tokens')},
                  http_elapsed_seconds=elapsed, identity_scope=IDENTITY_SCOPE,
                  procedure_revision=PROCEDURES[arm])
    validate_result(data, profile, arm, result)
    return result


def cases():
    require(sha(ROOT/CASE_FILE) == CASE_SHA256, 'Contrast inputs changed')
    record = json.loads((ROOT/CASE_FILE).read_text())
    result = record['cases']
    require(len(result) == 14 and len({c['id'] for c in result}) == 14
            and pipeline.digest(result) == record['cases_sha256'], 'Case denominator or bindings changed')
    source = ROOT/record['public_source_file']
    require(sha(source) == record['public_source_sha256'], 'Consumed public references changed')
    known = {c['id']: c for c in json.loads(source.read_text())['cases']}
    require(result[-2:] == [known['CUAD-230e6c3cbd2f58c1'], known['CUAD-2953b446ce68501f']], 'Public references changed')
    return result


def plan_for(profile):
    validate_profile(profile)
    selected = cases()
    slots = []
    for index, case in enumerate(selected):
        arms = ('control', 'treatment') if index % 2 == 0 else ('treatment', 'control')
        for arm in arms:
            slots.append({'case_id': case['id'], 'arm': arm,
                          'messages_sha256': pipeline.digest(build_messages(case['input'], arm))})
    return {'profile': profile, 'cases': selected, 'slots': slots}


def source_hashes():
    names = ['clause_decision_experiment_v8.py', 'clause_evidence_composition.py',
             'tests/test_clause_decision_experiment_v8.py', 'tests/test_clause_evidence_v7.py',
             'docs/clause-decision-experiment-v8.md', CASE_FILE, PREREQUISITE]
    return {**pipeline.sources(), **{n: sha(ROOT/n) for n in names}}


def verify_prerequisite():
    require(sha(ROOT/PREREQUISITE) == PREREQUISITE_SHA256, 'V7 development prerequisite changed')
    prior = json.loads((ROOT/PREREQUISITE).read_text())
    require(prior['development_replay_gate'] == 'GREEN', 'V7 prerequisite did not pass')
    for name, pin in {**prior['source_sha256'], **prior['input_file_sha256']}.items():
        require(sha(ROOT/name) == pin, 'V7 prerequisite source or input changed')


def prepare(profile, local, freeze):
    local, freeze = Path(local), Path(freeze)
    if local.exists() or freeze.exists():
        raise FileExistsError('Experiment already prepared')
    verify_prerequisite()
    plan = plan_for(profile)
    raw = encoded(plan)
    record = {'schema_version': 'fabric.renewal-decision-experiment/v8', 'at': datetime.now(timezone.utc).isoformat(),
              'source_sha256': source_hashes(), 'plan_sha256': hashlib.sha256(raw).hexdigest(),
              'cases_sha256': pipeline.digest(plan['cases']), 'profile_sha256': pipeline.digest(profile),
              'profile': {k: v for k, v in profile.items() if k != 'api_base'},
              'destination_sha256': hashlib.sha256(profile['api_base'].encode()).hexdigest(),
              'planned_cases': 14, 'planned_model_calls': 28, 'planned_baseline_decisions': 14,
              'completion_gap_seconds': 31, 'worker_deadline_seconds': 40, 'automatic_retries': 0,
              'authorizes_execution': False}
    local.mkdir(parents=True, mode=0o700)
    exclusive(local/'plan.json', raw)
    freeze.parent.mkdir(parents=True, exist_ok=True)
    exclusive(freeze, encoded(record))
    return record


def load(local, freeze):
    record = json.loads(Path(freeze).read_text())
    raw = (Path(local)/'plan.json').read_bytes()
    require(set(record) == {'schema_version', 'at', 'source_sha256', 'plan_sha256', 'cases_sha256',
                           'profile_sha256', 'profile', 'destination_sha256', 'planned_cases', 'planned_model_calls',
                           'planned_baseline_decisions', 'completion_gap_seconds', 'worker_deadline_seconds',
                           'automatic_retries', 'authorizes_execution'}, 'Unexpected freeze fields')
    timestamp(record['at'])
    require(record.get('schema_version') == 'fabric.renewal-decision-experiment/v8'
            and record.get('source_sha256') == source_hashes()
            and record.get('plan_sha256') == hashlib.sha256(raw).hexdigest(), 'Frozen source or plan changed')
    plan = json.loads(raw)
    require(plan == plan_for(plan['profile']) and record['profile_sha256'] == pipeline.digest(plan['profile'])
            and record['profile'] == {k: v for k, v in plan['profile'].items() if k != 'api_base'}
            and record['destination_sha256'] == hashlib.sha256(plan['profile']['api_base'].encode()).hexdigest()
            and record['cases_sha256'] == pipeline.digest(plan['cases'])
            and record['planned_cases'] == 14 and record['planned_model_calls'] == 28
            and record['planned_baseline_decisions'] == 14 and record['completion_gap_seconds'] == 31
            and record['worker_deadline_seconds'] == 40 and record['automatic_retries'] == 0
            and record['authorizes_execution'] is False, 'Frozen experiment contract changed')
    require(all(type(record[k]) is int for k in ('planned_cases', 'planned_model_calls', 'planned_baseline_decisions',
                'completion_gap_seconds', 'worker_deadline_seconds', 'automatic_retries')), 'Noninteger freeze budget')
    verify_prerequisite()
    return plan


def require_committed(freeze):
    record = json.loads(Path(freeze).read_text())
    files = {**record['source_sha256'], str(Path(freeze).resolve().relative_to(ROOT)): sha(freeze)}
    for name, pin in files.items():
        result = subprocess.run(['git', 'show', 'HEAD:'+name], cwd=ROOT, capture_output=True, check=True)
        require(hashlib.sha256(result.stdout).hexdigest() == pin, 'Implementation and freeze must be committed')


def claim(local, freeze):
    marker = {'schema_version': 'fabric.renewal-experiment-started/v8', 'at': datetime.now(timezone.utc).isoformat(),
              'freeze_sha256': sha(freeze), 'attempt_consumed': True, 'automatic_retries': 0}
    CLAIM_ROOT.mkdir(parents=True, exist_ok=True, mode=0o700)
    exclusive(CLAIM_ROOT/(marker['freeze_sha256']+'.json'), encoded(marker))
    exclusive(Path(local)/'experiment-started.json', encoded(marker))
    return marker


def execute_one(data, profile, arm):
    try:
        worker = subprocess.run([sys.executable, str(Path(__file__)), '_invoke'],
                                input=json.dumps({'data': data, 'profile': profile, 'arm': arm}),
                                capture_output=True, text=True, timeout=40, check=True)
        result = json.loads(worker.stdout)
        validate_result(data, profile, arm, result)
        return {'outcome': 'completed', 'result': result, 'error_type': None}
    except subprocess.TimeoutExpired:
        return {'outcome': 'deadline_exceeded', 'result': None, 'error_type': 'TimeoutExpired'}
    except Exception as error:
        return {'outcome': 'adapter_failure', 'result': None, 'error_type': type(error).__name__}


def timestamp(value):
    try:
        result = datetime.fromisoformat(value)
    except (ValueError, TypeError):
        raise ValueError('Invalid timestamp') from None
    require(result.utcoffset() is not None, 'Timestamp lacks timezone')
    return result


def summarize(plan, rows):
    require(plan == plan_for(plan['profile']), 'Plan binding changed')
    require(isinstance(rows, list) and 0 < len(rows) <= 28, 'Missing or extra trial rows')
    selected = {c['id']: c for c in plan['cases']}
    statistics = {arm: Counter(planned=14, completed=0, raw_correct=0, final_correct=0,
                              automatic_completions=0, correct_reviews=0) for arm in PROCEDURES}
    decisions = {}
    previous = None
    for index, row in enumerate(rows):
        slot = plan['slots'][index]
        require(set(row) == {'case_id', 'arm', 'started_at', 'finished_at', 'outcome', 'result', 'error_type'}
                and row['case_id'] == slot['case_id'] and row['arm'] == slot['arm'], 'Row coverage or order changed')
        started, finished = timestamp(row['started_at']), timestamp(row['finished_at'])
        require(finished >= started and (previous is None or (started-previous).total_seconds() >= 31), 'Invalid time or pacing')
        previous = finished
        case = selected[row['case_id']]
        if row['outcome'] == 'completed':
            require(row['error_type'] is None and (finished-started).total_seconds() <= 40, 'Completed row exceeded deadline')
            validate_result(case['input'], plan['profile'], row['arm'], row['result'])
            result = row['result']
            correct = result['answer'] == case['reference']
            statistics[row['arm']].update(completed=1, raw_correct=int(result['raw_model_answer'] == case['reference']),
                final_correct=int(correct), automatic_completions=int(correct and result['answer']['decision'] != 'needs_review'),
                correct_reviews=int(correct and result['answer']['decision'] == 'needs_review'))
            decisions[(row['case_id'], row['arm'])] = correct
        else:
            require(row['outcome'] in {'deadline_exceeded', 'adapter_failure'} and row['result'] is None
                    and isinstance(row['error_type'], str) and index == len(rows)-1, 'Invalid mechanical stop')
    require(len(rows) == 28 or rows[-1]['outcome'] != 'completed', 'Missing successful-tail outcomes')
    complete_count = sum(r['outcome'] == 'completed' for r in rows)
    regressions = [c['id'] for c in plan['cases'] if decisions.get((c['id'], 'control')) is True
                   and decisions.get((c['id'], 'treatment')) is False]
    baseline = [{'case_id': c['id'], 'answer': clause.baseline(c['input']),
                 'reference': c['reference'], 'correct': clause.baseline(c['input']) == c['reference']} for c in plan['cases']]
    return {'schema_version': 'fabric.renewal-experiment-summary/v8', 'planned_cases': 14,
            'planned_model_calls': 28, 'attempted_model_slots': len(rows), 'completed_model_calls': complete_count,
            'unrun_model_calls': 28-len(rows), 'automatic_retries': 0,
            'failed_worker_completion_call_count': 'unknown, at most one per failed worker',
            'arm_statistics': {arm: dict(counts) for arm, counts in statistics.items()},
            'treatment_regressions': regressions, 'baseline': baseline,
            'stage_passed': complete_count == 28 and statistics['treatment']['final_correct'] == 14 and not regressions,
            'treatment_advantage_observed': complete_count == 28 and statistics['treatment']['final_correct'] > statistics['control']['final_correct'],
            'rows_sha256': pipeline.digest(rows), 'fresh_quality_gate': 'AMBER', 'eligible': False,
            'authorizes_execution': False, 'scope': 'Paired exposed development; not fresh qualification, scale, value or learning transfer'}


def audit(local, freeze):
    local = Path(local)
    plan = load(local, freeze)
    marker = json.loads((local/'experiment-started.json').read_text())
    require(set(marker) == {'schema_version', 'at', 'freeze_sha256', 'attempt_consumed', 'automatic_retries'}
            and marker['schema_version'] == 'fabric.renewal-experiment-started/v8'
            and marker == json.loads((CLAIM_ROOT/(sha(freeze)+'.json')).read_text())
            and marker['freeze_sha256'] == sha(freeze) and marker['attempt_consumed'] is True
            and type(marker['automatic_retries']) is int and marker['automatic_retries'] == 0, 'Experiment claim changed')
    rows = [json.loads(s) for s in (local/'trials.jsonl').read_text().splitlines()]
    require(all(timestamp(r['started_at']) >= timestamp(marker['at']) for r in rows), 'Trial predates claim')
    return summarize(plan, rows), rows, marker


def run(local, freeze):
    local = Path(local)
    plan = load(local, freeze)
    require_committed(freeze)
    proxy.credentials(plan['profile'])
    claim(local, freeze)
    exclusive(local/'trials.jsonl', b'')
    selected = {c['id']: c for c in plan['cases']}
    last_finished = None
    for index, slot in enumerate(plan['slots']):
        if last_finished is not None:
            time.sleep(max(0, 31-(time.monotonic()-last_finished)))
        load(local, freeze)
        row = {'case_id': slot['case_id'], 'arm': slot['arm'], 'started_at': datetime.now(timezone.utc).isoformat()}
        row.update(execute_one(selected[slot['case_id']]['input'], plan['profile'], slot['arm']))
        row['finished_at'] = datetime.now(timezone.utc).isoformat()
        last_finished = time.monotonic()
        if row['outcome'] == 'completed' and (timestamp(row['finished_at'])-timestamp(row['started_at'])).total_seconds() > 40:
            row.update(outcome='deadline_exceeded', result=None, error_type='WorkerDeadline')
        with (local/'trials.jsonl').open('a') as stream:
            stream.write(json.dumps(row)+'\n'); stream.flush(); os.fsync(stream.fileno())
        print(json.dumps({'completed_slots': index+1, 'planned_slots': 28, 'arm': slot['arm'], 'outcome': row['outcome']}), flush=True)
        if row['outcome'] != 'completed':
            break
    summary, _, _ = audit(local, freeze)
    exclusive(local/'summary.json', encoded(summary))
    return summary


def main():
    if sys.argv[1:] == ['_invoke']:
        try:
            payload = json.load(sys.stdin)
            require(set(payload) == {'data', 'profile', 'arm'}, 'Worker received undeclared fields')
            print(json.dumps(complete(payload['data'], payload['profile'], payload['arm'])))
            return 0
        except Exception as error:
            print(json.dumps({'error_type': type(error).__name__}))
            return 2
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('freeze', 'run', 'audit'))
    parser.add_argument('--local-dir', type=Path, required=True)
    parser.add_argument('--freeze', type=Path, required=True)
    parser.add_argument('--connection', type=Path)
    parser.add_argument('--output-dir', type=Path)
    args = parser.parse_args()
    if args.mode == 'audit':
        require(args.output_dir is not None, 'Audit output directory required')
        summary, rows, marker = audit(args.local_dir, args.freeze)
        args.output_dir.mkdir(parents=True, exist_ok=False)
        for name, value in [('summary.json', summary), ('experiment-started.json', marker)]:
            exclusive(args.output_dir/name, encoded(value))
        exclusive(args.output_dir/'trials.jsonl', ''.join(json.dumps(r)+'\n' for r in rows).encode())
        print(json.dumps({'stage_passed': summary['stage_passed'], 'arm_statistics': summary['arm_statistics']}))
        return 0
    require(args.connection is not None, 'Private runtime connection required')
    connection = json.loads(args.connection.read_text())
    profile = {k: connection[k] for k in ('id', 'api_base', 'model', 'system_fingerprint')}
    profile['id'] += '-evidence-128'
    profile.update(max_tokens=128, timeout_seconds=30)
    require(profile['model'] == 'qwen3-4b-instruct-2507-cpu' and profile['system_fingerprint'] == 'b11610-091b6a7fc',
            'Declared pilot identity changed')
    if args.mode == 'freeze':
        record = prepare(profile, args.local_dir, args.freeze)
        print(json.dumps({'planned_model_calls': record['planned_model_calls'], 'candidate_calls': 0}))
        return 0
    require(profile == load(args.local_dir, args.freeze)['profile'], 'Connection does not match frozen profile')
    os.environ.update(FOLSOM_PROXY_API_BASE=profile['api_base'], FOLSOM_PROXY_KEY_FILE=connection['api_key_file'],
                      FOLSOM_PROXY_INFERENCE_ENABLED='1')
    summary = run(args.local_dir, args.freeze)
    print(json.dumps({'stage_passed': summary['stage_passed'], 'arm_statistics': summary['arm_statistics']}))
    return 0 if summary['stage_passed'] else 2


if __name__ == '__main__':
    raise SystemExit(main())
