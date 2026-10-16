"""One-attempt fresh v4 qualification using the unchanged v14 worker and the owner-repurposed v3 confirmation cohort."""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re
import time
import clause_combined_development_v14 as development
import clause_reference_v3 as references
import public_benchmark as benchmark

ROOT = Path(__file__).resolve().parent
CLAIM_ROOT = ROOT.parent/'.clause-confirmation-claims'
IDENTITY = 'fabric.fresh-clause-runner/v4'
ARTIFACTS = ('summary.json', 'trials.jsonl', 'experiment-started.json')
REPURPOSE_PATH = 'evidence/clause-reference-v4/owner-decision.json'
V14_RESULTS = 'evidence/clause-combined-development-v14/results/'
V14_FREEZE = 'evidence/clause-combined-development-v14/pre-run-freeze.json'
V3_QUALIFICATION_SUMMARY = 'evidence/fresh-clause-qualification-v3/results/summary.json'
require_ready = development.require_ready
execute_one = development.execute_one
credentials = development.candidate.proxy.credentials
now = development.now
sha = development.sha
encoded = development.encoded
exclusive = development.exclusive
require = development.require
timestamp = development.timestamp
canonical = development.canonical


def foundation(profile):
    development.require_runtime_profile(profile)
    development.verify_prerequisite(profile)
    summary = development.read(V14_RESULTS+'summary.json')
    marker = development.read(V14_RESULTS+'experiment-started.json')
    integrity = development.read(V14_RESULTS+'integrity-check.json')
    ci = development.read(V14_RESULTS+'ci-before-dispatch.json')
    rows = [json.loads(line) for line in (ROOT/(V14_RESULTS+'trials.jsonl')).read_text().splitlines()]
    require(len(rows) == 73, 'Complete v14 denominator changed')
    reconstructed = development.summarize(development.plan_for(profile), rows)
    require(canonical(reconstructed) == canonical(summary) and summary['stage_passed'] is True
            and summary['completed_model_calls'] == 73 and summary['final_correct'] == 73
            and summary['unrun_model_calls'] == 0, 'Complete v14 pass cannot be reconstructed')
    require(integrity['audit_processes'] == 2 and integrity['all_three_artifacts_byte_identical'] is True
            and integrity['frozen_sources_unchanged'] is True and integrity['frozen_source_files'] == 112
            and integrity['freeze_sha256'] == sha(ROOT/V14_FREEZE)
            and all(sha(ROOT/(V14_RESULTS+name)) == pin for name, pin in integrity['artifact_sha256'].items()),
            'V14 audit proof changed')
    require(marker['attempt_consumed'] is True and marker['automatic_retries'] == 0
            and marker['freeze_sha256'] == integrity['freeze_sha256']
            and ci['headSha'] == marker['head_sha'] and ci['status'] == 'completed' and ci['conclusion'] == 'success'
            and timestamp(development.read(V14_FREEZE)['at']) <= timestamp(ci['observed_at']) <= timestamp(marker['at']) <= timestamp(rows[0]['started_at']),
            'V14 claim or CI proof changed')
    prior = development.read(V3_QUALIFICATION_SUMMARY)
    require(prior['stage_passed'] is False and prior['final_correct'] == 38
            and prior['completed_model_calls'] == 40, 'Failed v3 qualification changed')
    repurpose = development.read(REPURPOSE_PATH)
    require(repurpose['owner_decision'] == 'approved' and repurpose['cohort_size'] == 40
            and repurpose['prior_qualification_remains_red'] is True
            and repurpose['authorizes_execution'] is False, 'Repurposing decision changed')
    adopted = references.load_references()
    cohort = adopted['cohorts']['confirmation']
    require(benchmark.digest(sorted(case['id'] for case in cohort)) == repurpose['cohort_case_ids_sha256'],
            'Repurposed cohort binding changed')
    names = [V14_FREEZE, V14_RESULTS+'summary.json', V14_RESULTS+'trials.jsonl',
             V14_RESULTS+'experiment-started.json', V14_RESULTS+'integrity-check.json',
             V14_RESULTS+'ci-before-dispatch.json', V3_QUALIFICATION_SUMMARY, REPURPOSE_PATH,
             'fresh_clause_runner_v4.py', 'tests/test_fresh_clause_runner_v4.py',
             'docs/fresh-clause-qualification-protocol-v4.md']
    pins = {**development.source_hashes(), **references.FILE_PINS, **{name: sha(ROOT/name) for name in names}}
    return {'cohorts': adopted['cohorts'], 'adoption_sha256': references.ADOPTION_SHA256,
            'approval_sha256': references.APPROVAL_SHA256, 'repurpose_sha256': sha(ROOT/REPURPOSE_PATH),
            'prerequisite': {'summary': summary, 'integrity': integrity, 'repurpose': repurpose,
                             'prior_qualification': prior},
            'source_sha256': pins}


def plan_for(stage, profile):
    require(stage == 'qualification', 'Only the repurposed qualification stage exists in this runner')
    adopted = foundation(profile)
    prerequisite = adopted['prerequisite']
    require(prerequisite['summary']['stage_passed'] is True and prerequisite['summary']['final_correct'] == 73,
            'Complete v14 development pass required')
    require(prerequisite['integrity']['audit_processes'] == 2
            and prerequisite['integrity']['all_three_artifacts_byte_identical'] is True, 'V14 audit proof required')
    require(prerequisite['repurpose']['owner_decision'] == 'approved', 'Owner repurposing decision required')
    require(prerequisite['prior_qualification']['stage_passed'] is False, 'Failed v3 qualification must remain RED')
    cases = adopted['cohorts']['confirmation']
    require(len(cases) == 40 and len({case['id'] for case in cases}) == 40
            and all(set(case['input']) == {'category', 'excerpt'} for case in cases), 'Complete fixed cohort required')
    require(benchmark.digest(sorted(case['id'] for case in cases)) == prerequisite['repurpose']['cohort_case_ids_sha256'],
            'Repurposed cohort binding changed')
    baseline = [{'case_id': case['id'], 'answer': development.candidate.clause.baseline(case['input']),
                 'reference': case['reference'],
                 'correct': development.candidate.clause.baseline(case['input']) == case['reference']}
                for case in cases]
    return {'schema_version': IDENTITY+'-plan', 'stage': 'qualification', 'profile': profile, 'cases': cases,
            'adoption_sha256': adopted['adoption_sha256'], 'approval_sha256': adopted['approval_sha256'],
            'repurpose_sha256': adopted['repurpose_sha256'],
            'slots': [{'case_id': case['id'], 'procedure_revision': development.worker.PROCEDURE,
                       'messages_sha256': benchmark.digest(development.worker.build_messages(case['input']))}
                      for case in cases],
            'baseline': baseline}


def freeze_record(plan, at):
    timestamp(at)
    require(canonical(plan) == canonical(plan_for(plan['stage'], plan['profile'])), 'Fresh plan changed')
    profile = plan['profile']
    return {'schema_version': IDENTITY, 'at': at, 'stage': plan['stage'],
            'source_sha256': foundation(profile)['source_sha256'],
            'plan_sha256': hashlib.sha256(encoded(plan)).hexdigest(), 'cases_sha256': benchmark.digest(plan['cases']),
            'slots_sha256': benchmark.digest(plan['slots']), 'adoption_sha256': plan['adoption_sha256'],
            'approval_sha256': plan['approval_sha256'], 'repurpose_sha256': plan['repurpose_sha256'],
            'profile_sha256': benchmark.digest(profile), 'profile': {k: v for k, v in profile.items() if k != 'api_base'},
            'destination_sha256': hashlib.sha256(profile['api_base'].encode()).hexdigest(),
            'planned_cases': 40, 'planned_model_calls': 40, 'planned_baseline_decisions': 40,
            'completion_gap_seconds': 31, 'worker_deadline_seconds': 40, 'http_deadline_seconds': 30,
            'maximum_context_tokens': 4096, 'maximum_output_tokens': 128, 'temperature': 0, 'seed': 0,
            'maximum_active_requests': 1, 'automatic_retries': 0, 'authorizes_execution': False}


def cohort_key(plan):
    return benchmark.digest(sorted(case['id'] for case in plan['cases']))


def prepare(profile, local, freeze):
    local, freeze = Path(local), Path(freeze)
    if local.exists() or freeze.exists():
        raise FileExistsError('Fresh stage already prepared')
    plan = plan_for('qualification', profile)
    if (CLAIM_ROOT/(cohort_key(plan)+'.json')).exists():
        raise FileExistsError('Cohort attempt already consumed')
    record = freeze_record(plan, now())
    local.mkdir(parents=True, mode=0o700)
    exclusive(local/'plan.json', encoded(plan))
    freeze.parent.mkdir(parents=True, exist_ok=True)
    exclusive(freeze, encoded(record))
    return record


def load(local, freeze):
    record = json.loads(Path(freeze).read_text())
    raw = (Path(local)/'plan.json').read_bytes()
    plan = json.loads(raw)
    require(hashlib.sha256(raw).hexdigest() == record.get('plan_sha256'), 'Private plan bytes changed')
    require(canonical(record) == canonical(freeze_record(plan, record.get('at'))), 'Frozen contract or source changed')
    return plan


def claim(local, freeze, head):
    plan = load(local, freeze)
    require(isinstance(head, str) and re.fullmatch('[a-f0-9]{40}', head), 'Invalid commit identity')
    marker = {'schema_version': IDENTITY+'-started', 'stage': plan['stage'], 'at': now(),
              'cohort_sha256': cohort_key(plan), 'freeze_sha256': sha(freeze), 'head_sha': head,
              'attempt_consumed': True, 'automatic_retries': 0}
    require(timestamp(marker['at']) >= timestamp(json.loads(Path(freeze).read_text())['at']), 'Claim predates freeze')
    CLAIM_ROOT.mkdir(parents=True, exist_ok=True, mode=0o700)
    exclusive(CLAIM_ROOT/(cohort_key(plan)+'.json'), encoded(marker))
    exclusive(Path(local)/'experiment-started.json', encoded(marker))
    return marker


def summarize(plan, rows):
    require(canonical(plan) == canonical(plan_for(plan['stage'], plan['profile'])), 'Scoring plan changed')
    require(isinstance(rows, list) and 0 < len(rows) <= 40, 'Missing or extra journal rows')
    totals = Counter(completed=0, raw_correct=0, final_correct=0, automatic_completions=0, correct_reviews=0,
                     unnecessary_reviews=0, beneficial_checker_changes=0, harmful_checker_changes=0)
    decisions = []
    last_finished = None
    for index, row in enumerate(rows):
        case = plan['cases'][index]
        require(isinstance(row, dict) and set(row) == {'case_id', 'started_at', 'finished_at', 'outcome', 'result', 'diagnostics'}
                and row['case_id'] == case['id'], 'Journal coverage or order changed')
        started, finished = timestamp(row['started_at']), timestamp(row['finished_at'])
        require(finished >= started and (last_finished is None or (started-last_finished).total_seconds() >= 31),
                'Timing or completion interval changed')
        last_finished = finished
        development.validated_observation(case['input'], plan['profile'], {k: row[k] for k in ('outcome', 'result', 'diagnostics')})
        if row['outcome'] == 'completed':
            require((finished-started).total_seconds() <= 40, 'Completed worker exceeded deadline')
            result = row['result']
            correct, raw_correct = result['answer'] == case['reference'], result['raw_model_answer'] == case['reference']
            totals.update(completed=1, raw_correct=int(raw_correct), final_correct=int(correct),
                          automatic_completions=int(correct and result['answer']['decision'] != 'needs_review'),
                          correct_reviews=int(correct and result['answer']['decision'] == 'needs_review'),
                          unnecessary_reviews=int(not correct and result['answer']['decision'] == 'needs_review'),
                          beneficial_checker_changes=int(correct and not raw_correct), harmful_checker_changes=int(raw_correct and not correct))
            decisions.append({'case_id': case['id'], 'reference': case['reference'], 'raw': result['raw_model_answer'],
                              'final': result['answer'], 'correct': correct})
        else:
            require(index == len(rows)-1, 'Journal continues after mechanical stop')
    require(len(rows) == 40 or rows[-1]['outcome'] != 'completed', 'Successful-tail outcomes missing')
    return {'schema_version': IDENTITY+'-summary', 'stage': plan['stage'], 'planned_cases': 40,
            'planned_model_calls': 40, 'planned_baseline_decisions': 40, 'planned_decisions': 80,
            'attempted_model_slots': len(rows), 'completed_model_calls': totals['completed'],
            'unrun_model_calls': 40-len(rows), 'unrun_case_ids': [case['id'] for case in plan['cases'][len(rows):]],
            'completed_baseline_decisions': 40, 'completed_decisions': 40+totals['completed'], 'automatic_retries': 0,
            **dict(totals), 'decisions': decisions, 'baseline': plan['baseline'],
            'baseline_correct': sum(row['correct'] for row in plan['baseline']), 'failure_observation': rows[-1]['diagnostics'],
            'rows_sha256': benchmark.digest(rows), 'stage_passed': totals['completed'] == totals['final_correct'] == 40,
            'eligible': False, 'authorizes_execution': False,
            'scope': 'Fixed repurposed public cohort under owner-adopted model-review references; no scale, business value, learning or production authority'}


def audit(local, freeze):
    local = Path(local)
    plan = load(local, freeze)
    marker = json.loads((local/'experiment-started.json').read_text())
    require(isinstance(marker, dict) and set(marker) == {'schema_version', 'stage', 'at', 'cohort_sha256', 'freeze_sha256', 'head_sha', 'attempt_consumed', 'automatic_retries'}
            and marker['schema_version'] == IDENTITY+'-started' and marker['stage'] == plan['stage']
            and canonical(marker) == canonical(json.loads((CLAIM_ROOT/(cohort_key(plan)+'.json')).read_text()))
            and marker['cohort_sha256'] == cohort_key(plan) and marker['freeze_sha256'] == sha(freeze)
            and marker['attempt_consumed'] is True and type(marker['automatic_retries']) is int and marker['automatic_retries'] == 0
            and isinstance(marker['head_sha'], str) and re.fullmatch('[a-f0-9]{40}', marker['head_sha']), 'Claim changed')
    require(timestamp(marker['at']) >= timestamp(json.loads(Path(freeze).read_text())['at']), 'Claim predates freeze')
    rows = [json.loads(line) for line in (local/'trials.jsonl').read_text().splitlines()]
    require(all(timestamp(row['started_at']) >= timestamp(marker['at']) for row in rows), 'Trial predates claim')
    return summarize(plan, rows), rows, marker


def artifact_bytes(result, rows, marker):
    return {'summary.json': encoded(result), 'trials.jsonl': ''.join(json.dumps(row)+'\n' for row in rows).encode(),
            'experiment-started.json': encoded(marker)}


def write_audit(local, freeze, output):
    output = Path(output)
    if output.exists():
        raise FileExistsError('Audit output already exists')
    result, rows, marker = audit(local, freeze)
    output.mkdir(parents=True, exist_ok=False)
    for name, raw in artifact_bytes(result, rows, marker).items():
        exclusive(output/name, raw)
    return result


def run(local, freeze, ci):
    local = Path(local)
    plan = load(local, freeze)
    head = require_ready(freeze, ci)
    credentials(plan['profile'])
    claim(local, freeze, head)
    rows, inflight, last_finished = [], None, None
    try:
        exclusive(local/'trials.jsonl', b'')
        for case in plan['cases']:
            if last_finished is not None:
                time.sleep(max(0.0, 31.0-(time.monotonic()-last_finished)))
            load(local, freeze)
            row = {'case_id': case['id'], 'started_at': now()}
            inflight = case['id']
            begun = time.monotonic()
            value = execute_one(case['input'], plan['profile'])
            finished = now()
            duration = time.monotonic()-begun
            last_finished = time.monotonic()
            try:
                development.validated_observation(case['input'], plan['profile'], value)
            except Exception:
                value = development.observer.uncertain('invalid_worker_protocol')
            if duration > 40 or (timestamp(finished)-timestamp(row['started_at'])).total_seconds() > 40:
                value = development.observer.uncertain('worker_deadline', 'validation', 'deadline_exceeded')
            row.update(value, finished_at=finished)
            with (local/'trials.jsonl').open('a') as stream:
                stream.write(json.dumps(row)+'\n')
                stream.flush()
                os.fsync(stream.fileno())
            rows.append(row)
            inflight = None
            print(json.dumps({'recorded_slots': len(rows), 'planned_slots': 40, 'outcome': row['outcome'],
                              'diagnostics': row['diagnostics']}), flush=True)
            if row['outcome'] != 'completed':
                break
        result, _, _ = audit(local, freeze)
        exclusive(local/'summary.json', encoded(result))
        return result
    except BaseException as error:
        exclusive(local/'failure.json', encoded({'stage': plan['stage'], 'error_type': type(error).__name__,
            'attempt_consumed': True, 'retry_permitted': False, 'planned_model_calls': 40, 'planned_baseline_decisions': 40,
            'journal_rows': len(rows), 'inflight_case_id': inflight,
            'unrun_case_ids': [case['id'] for case in plan['cases'][len(rows)+int(inflight is not None):]]}))
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('freeze', 'run', 'audit'))
    parser.add_argument('--local-dir', type=Path, required=True)
    parser.add_argument('--freeze', type=Path, required=True)
    parser.add_argument('--connection', type=Path)
    parser.add_argument('--ci', type=Path)
    parser.add_argument('--output-dir', type=Path)
    args = parser.parse_args()
    if args.mode == 'audit':
        require(args.output_dir is not None, 'Exclusive audit output required')
        result = write_audit(args.local_dir, args.freeze, args.output_dir)
    else:
        require(args.connection is not None, 'Private connection required')
        connection = json.loads(args.connection.read_text())
        profile = {k: connection[k] for k in ('id', 'api_base', 'model', 'system_fingerprint')}
        profile['id'] += '-evidence-128'
        profile.update(max_tokens=128, timeout_seconds=30)
        if args.mode == 'freeze':
            prepare(profile, args.local_dir, args.freeze)
            print(json.dumps({'stage': 'qualification', 'planned_model_calls': 40, 'new_model_calls': 0}))
            return 0
        require(args.ci is not None and canonical(profile) == canonical(load(args.local_dir, args.freeze)['profile']),
                'Exact connection and CI required')
        os.environ.update(FOLSOM_PROXY_API_BASE=profile['api_base'], FOLSOM_PROXY_KEY_FILE=connection['api_key_file'],
                          FOLSOM_PROXY_INFERENCE_ENABLED='1')
        result = run(args.local_dir, args.freeze, json.loads(args.ci.read_text()))
    print(json.dumps({k: result[k] for k in ('stage', 'stage_passed', 'completed_model_calls', 'raw_correct', 'final_correct', 'failure_observation')}))
    return 0 if result['stage_passed'] else 2


if __name__ == '__main__':
    raise SystemExit(main())
