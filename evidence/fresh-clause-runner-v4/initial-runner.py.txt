"""One-attempt fresh stages using the unchanged v13 worker and adopted v3 references."""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re
import time
import clause_combined_development_v13 as development
import clause_reference_v3 as references
import fresh_reference_preparation_v3 as preparation
import public_benchmark as benchmark

ROOT = Path(__file__).resolve().parent
CLAIM_ROOT = ROOT.parent/'.clause-confirmation-claims'
IDENTITY = 'fabric.fresh-clause-runner/v3'
ARTIFACTS = ('summary.json', 'trials.jsonl', 'experiment-started.json')
PREPARATION_FREEZE = 'evidence/fresh-reference-v3/preparation-freeze.json'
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
    frozen = ROOT/PREPARATION_FREEZE
    record = preparation.load(ROOT.parent/'qualification-data/cuad-67faa0e-data.zip', frozen)
    first = preparation.verify_slot(frozen, 'first')
    second = preparation.verify_slot(frozen, 'second')
    integrity_path = ROOT/'evidence/fresh-reference-v3/integrity-check.json'
    integrity = json.loads(integrity_path.read_text())
    require(first['head_sha'] == second['head_sha']
            and integrity['freeze_sha256'] == sha(frozen)
            and type(integrity['preparation_processes']) is int and integrity['preparation_processes'] == 2
            and integrity['all_four_artifacts_byte_identical'] is True
            and integrity['sources_unchanged'] is True and integrity['source_files'] == len(record['source_sha256'])
            and set(integrity['artifact_sha256']) == set(preparation.NAMES), 'Preparation reproduction changed')
    for name in preparation.NAMES:
        raw = (preparation.LOCAL_ROOT/'first'/name).read_bytes()
        require(raw == (preparation.LOCAL_ROOT/'second'/name).read_bytes()
                == (preparation.PUBLIC/name).read_bytes()
                and hashlib.sha256(raw).hexdigest() == integrity['artifact_sha256'][name], 'Prepared artifact changed')
    adopted = references.load_references()
    approval_path = ROOT/'evidence/clause-reference-v3/owner-decision.json'
    require(benchmark.digest(json.loads(approval_path.read_text())) == references.APPROVAL_SHA256,
            'Published owner decision changed')
    names = [PREPARATION_FREEZE, 'evidence/fresh-reference-v3/integrity-check.json',
             'evidence/fresh-reference-v3/ci-before-preparation.json',
             'evidence/clause-reference-v3/adoption.json', 'evidence/clause-reference-v3/owner-decision.json',
             'evidence/clause-reference-v3/proposal.json', 'clause_reference_v3.py',
             'tests/test_clause_reference_v3.py', 'fresh_clause_runner_v3.py',
             'tests/test_fresh_clause_runner_v3.py', 'docs/fresh-clause-runner-v3.md']
    pins = {**record['source_sha256'], **references.FILE_PINS, **{name:sha(ROOT/name) for name in names}}
    return {'cohorts':adopted['cohorts'], 'adoption_sha256':references.ADOPTION_SHA256,
            'approval_sha256':references.APPROVAL_SHA256, 'source_sha256':pins}


def prior_binding(prior, profile, adopted):
    require(isinstance(prior, dict) and set(prior) == {'local','freeze','integrity','audit_one','audit_two'}
            and all(isinstance(value,str) and value for value in prior.values()), 'Complete qualification audit paths required')
    try:
        paths = {k:Path(v) for k,v in prior.items()}
        require(len({paths[k].resolve() for k in ('local','audit_one','audit_two')}) == 3,
                'Two distinct retained audit copies required')
        plan = load(paths['local'], paths['freeze'])
        require(plan['stage'] == 'qualification' and canonical(plan['profile']) == canonical(profile)
                and plan['adoption_sha256'] == adopted['adoption_sha256']
                and plan['approval_sha256'] == adopted['approval_sha256'], 'Qualification bindings differ')
        result, rows, marker = audit(paths['local'], paths['freeze'])
        require(result['stage_passed'] is True and result['final_correct'] == result['completed_model_calls'] == 40
                and result['completed_decisions'] == 80, 'Complete passing qualification required')
        contents = artifact_bytes(result, rows, marker)
        proof = json.loads(paths['integrity'].read_text())
        frozen = json.loads(paths['freeze'].read_text())
        hashes = {name:hashlib.sha256(raw).hexdigest() for name,raw in contents.items()}
        require(type(proof['audit_processes']) is int and proof['audit_processes'] == 2
                and proof['all_three_artifacts_byte_identical'] is True and proof['sources_unchanged'] is True
                and proof['freeze_sha256'] == sha(paths['freeze'])
                and type(proof['source_files']) is int and proof['source_files'] == len(frozen['source_sha256'])
                and canonical(proof['artifact_sha256']) == canonical(hashes), 'Qualification audit proof changed')
        for name,raw in contents.items():
            require(all((paths[key]/name).read_bytes() == raw for key in ('local','audit_one','audit_two')),
                    'Qualification original or audit artifact changed')
        return {'freeze_sha256':sha(paths['freeze']), 'integrity_sha256':sha(paths['integrity']),
                'artifact_sha256':hashes, 'last_finished_at':rows[-1]['finished_at']}
    except (OSError, KeyError, TypeError):
        raise ValueError('Missing or malformed qualification evidence') from None


def plan_for(stage, profile, prior=None):
    require(stage in ('qualification','confirmation'), 'Unknown fresh stage')
    require((stage == 'qualification' and prior is None) or (stage == 'confirmation' and prior is not None),
            'Qualification must precede confirmation')
    adopted = foundation(profile)
    cases = adopted['cohorts'][stage]
    require(len(cases) == 40 and len({c['id'] for c in cases}) == 40
            and all(set(c['input']) == {'category','excerpt'} for c in cases), 'Complete fixed cohort required')
    binding = prior_binding(prior, profile, adopted) if prior is not None else None
    baseline = [{'case_id':c['id'], 'answer':development.candidate.clause.baseline(c['input']),
                 'reference':c['reference'], 'correct':development.candidate.clause.baseline(c['input']) == c['reference']}
                for c in cases]
    return {'schema_version':IDENTITY+'-plan', 'stage':stage, 'profile':profile, 'cases':cases,
            'adoption_sha256':adopted['adoption_sha256'], 'approval_sha256':adopted['approval_sha256'],
            'slots':[{'case_id':c['id'], 'procedure_revision':development.worker.PROCEDURE,
                      'messages_sha256':benchmark.digest(development.worker.build_messages(c['input']))} for c in cases],
            'baseline':baseline, 'prior':prior, 'prior_binding':binding}


def freeze_record(plan, at):
    timestamp(at)
    require(canonical(plan) == canonical(plan_for(plan['stage'], plan['profile'], plan['prior'])), 'Fresh plan changed')
    profile = plan['profile']
    return {'schema_version':IDENTITY, 'at':at, 'stage':plan['stage'],
            'source_sha256':foundation(profile)['source_sha256'],
            'plan_sha256':hashlib.sha256(encoded(plan)).hexdigest(), 'cases_sha256':benchmark.digest(plan['cases']),
            'slots_sha256':benchmark.digest(plan['slots']), 'adoption_sha256':plan['adoption_sha256'],
            'approval_sha256':plan['approval_sha256'], 'prior_binding':plan['prior_binding'],
            'profile_sha256':benchmark.digest(profile), 'profile':{k:v for k,v in profile.items() if k != 'api_base'},
            'destination_sha256':hashlib.sha256(profile['api_base'].encode()).hexdigest(),
            'planned_cases':40, 'planned_model_calls':40, 'planned_baseline_decisions':40,
            'completion_gap_seconds':31, 'worker_deadline_seconds':40, 'http_deadline_seconds':30,
            'maximum_context_tokens':4096, 'maximum_output_tokens':128, 'temperature':0, 'seed':0,
            'maximum_active_requests':1, 'automatic_retries':0, 'authorizes_execution':False}


def cohort_key(plan):
    return benchmark.digest(sorted(c['id'] for c in plan['cases']))


def prepare(stage, profile, local, freeze, prior=None):
    local, freeze = Path(local), Path(freeze)
    if local.exists() or freeze.exists():
        raise FileExistsError('Fresh stage already prepared')
    plan = plan_for(stage, profile, prior)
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
    require(isinstance(head,str) and re.fullmatch('[a-f0-9]{40}',head), 'Invalid commit identity')
    marker = {'schema_version':IDENTITY+'-started', 'stage':plan['stage'], 'at':now(),
              'cohort_sha256':cohort_key(plan), 'freeze_sha256':sha(freeze), 'head_sha':head,
              'attempt_consumed':True, 'automatic_retries':0}
    require(timestamp(marker['at']) >= timestamp(json.loads(Path(freeze).read_text())['at']), 'Claim predates freeze')
    CLAIM_ROOT.mkdir(parents=True, exist_ok=True, mode=0o700)
    exclusive(CLAIM_ROOT/(cohort_key(plan)+'.json'), encoded(marker))
    exclusive(Path(local)/'experiment-started.json', encoded(marker))
    return marker


def summarize(plan, rows):
    require(canonical(plan) == canonical(plan_for(plan['stage'], plan['profile'], plan['prior'])), 'Scoring plan changed')
    require(isinstance(rows,list) and 0 < len(rows) <= 40, 'Missing or extra journal rows')
    totals = Counter(completed=0, raw_correct=0, final_correct=0, automatic_completions=0, correct_reviews=0,
                     unnecessary_reviews=0, beneficial_checker_changes=0, harmful_checker_changes=0)
    decisions = []
    last_finished = timestamp(plan['prior_binding']['last_finished_at']) if plan['prior_binding'] else None
    for index,row in enumerate(rows):
        case = plan['cases'][index]
        require(isinstance(row,dict) and set(row) == {'case_id','started_at','finished_at','outcome','result','diagnostics'}
                and row['case_id'] == case['id'], 'Journal coverage or order changed')
        started, finished = timestamp(row['started_at']), timestamp(row['finished_at'])
        require(finished >= started and (last_finished is None or (started-last_finished).total_seconds() >= 31),
                'Timing or completion interval changed')
        last_finished = finished
        development.validated_observation(case['input'], plan['profile'], {k:row[k] for k in ('outcome','result','diagnostics')})
        if row['outcome'] == 'completed':
            require((finished-started).total_seconds() <= 40, 'Completed worker exceeded deadline')
            result = row['result']
            correct, raw_correct = result['answer'] == case['reference'], result['raw_model_answer'] == case['reference']
            totals.update(completed=1, raw_correct=int(raw_correct), final_correct=int(correct),
                          automatic_completions=int(correct and result['answer']['decision'] != 'needs_review'),
                          correct_reviews=int(correct and result['answer']['decision'] == 'needs_review'),
                          unnecessary_reviews=int(not correct and result['answer']['decision'] == 'needs_review'),
                          beneficial_checker_changes=int(correct and not raw_correct), harmful_checker_changes=int(raw_correct and not correct))
            decisions.append({'case_id':case['id'], 'reference':case['reference'], 'raw':result['raw_model_answer'],
                              'final':result['answer'], 'correct':correct})
        else:
            require(index == len(rows)-1, 'Journal continues after mechanical stop')
    require(len(rows) == 40 or rows[-1]['outcome'] != 'completed', 'Successful-tail outcomes missing')
    return {'schema_version':IDENTITY+'-summary', 'stage':plan['stage'], 'planned_cases':40,
            'planned_model_calls':40, 'planned_baseline_decisions':40, 'planned_decisions':80,
            'attempted_model_slots':len(rows), 'completed_model_calls':totals['completed'],
            'unrun_model_calls':40-len(rows), 'unrun_case_ids':[c['id'] for c in plan['cases'][len(rows):]],
            'completed_baseline_decisions':40, 'completed_decisions':40+totals['completed'], 'automatic_retries':0,
            **dict(totals), 'decisions':decisions, 'baseline':plan['baseline'],
            'baseline_correct':sum(row['correct'] for row in plan['baseline']), 'failure_observation':rows[-1]['diagnostics'],
            'rows_sha256':benchmark.digest(rows), 'stage_passed':totals['completed'] == totals['final_correct'] == 40,
            'eligible':False, 'authorizes_execution':False,
            'scope':'Fixed public cohort under owner-adopted model-review references; no scale, business value, learning or production authority'}


def audit(local, freeze):
    local = Path(local)
    plan = load(local, freeze)
    marker = json.loads((local/'experiment-started.json').read_text())
    require(isinstance(marker,dict) and set(marker) == {'schema_version','stage','at','cohort_sha256','freeze_sha256','head_sha','attempt_consumed','automatic_retries'}
            and marker['schema_version'] == IDENTITY+'-started' and marker['stage'] == plan['stage']
            and canonical(marker) == canonical(json.loads((CLAIM_ROOT/(cohort_key(plan)+'.json')).read_text()))
            and marker['cohort_sha256'] == cohort_key(plan) and marker['freeze_sha256'] == sha(freeze)
            and marker['attempt_consumed'] is True and type(marker['automatic_retries']) is int and marker['automatic_retries'] == 0
            and isinstance(marker['head_sha'],str) and re.fullmatch('[a-f0-9]{40}',marker['head_sha']), 'Claim changed')
    require(timestamp(marker['at']) >= timestamp(json.loads(Path(freeze).read_text())['at']), 'Claim predates freeze')
    rows = [json.loads(line) for line in (local/'trials.jsonl').read_text().splitlines()]
    require(all(timestamp(r['started_at']) >= timestamp(marker['at']) for r in rows), 'Trial predates claim')
    return summarize(plan, rows), rows, marker


def artifact_bytes(result, rows, marker):
    return {'summary.json':encoded(result), 'trials.jsonl':''.join(json.dumps(row)+'\n' for row in rows).encode(),
            'experiment-started.json':encoded(marker)}


def write_audit(local, freeze, output):
    output = Path(output)
    if output.exists():
        raise FileExistsError('Audit output already exists')
    result, rows, marker = audit(local, freeze)
    output.mkdir(parents=True, exist_ok=False)
    for name,raw in artifact_bytes(result, rows, marker).items():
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
            elif plan['prior_binding']:
                delay = 31.0-(timestamp(now())-timestamp(plan['prior_binding']['last_finished_at'])).total_seconds()
                if delay > 0:
                    time.sleep(delay)
            load(local, freeze)
            row = {'case_id':case['id'], 'started_at':now()}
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
            print(json.dumps({'recorded_slots':len(rows), 'planned_slots':40, 'outcome':row['outcome'],
                              'diagnostics':row['diagnostics']}), flush=True)
            if row['outcome'] != 'completed':
                break
        result, _, _ = audit(local, freeze)
        exclusive(local/'summary.json', encoded(result))
        return result
    except BaseException as error:
        exclusive(local/'failure.json', encoded({'stage':plan['stage'], 'error_type':type(error).__name__,
            'attempt_consumed':True, 'retry_permitted':False, 'planned_model_calls':40, 'planned_baseline_decisions':40,
            'journal_rows':len(rows), 'inflight_case_id':inflight,
            'unrun_case_ids':[c['id'] for c in plan['cases'][len(rows)+int(inflight is not None):]]}))
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('freeze','run','audit'))
    parser.add_argument('--local-dir', type=Path, required=True)
    parser.add_argument('--freeze', type=Path, required=True)
    parser.add_argument('--stage', choices=('qualification','confirmation'))
    parser.add_argument('--connection', type=Path)
    parser.add_argument('--ci', type=Path)
    parser.add_argument('--prior', type=Path)
    parser.add_argument('--output-dir', type=Path)
    args = parser.parse_args()
    if args.mode == 'audit':
        require(args.output_dir is not None, 'Exclusive audit output required')
        result = write_audit(args.local_dir, args.freeze, args.output_dir)
    else:
        require(args.connection is not None, 'Private connection required')
        connection = json.loads(args.connection.read_text())
        profile = {k:connection[k] for k in ('id','api_base','model','system_fingerprint')}
        profile['id'] += '-evidence-128'
        profile.update(max_tokens=128, timeout_seconds=30)
        if args.mode == 'freeze':
            require(args.stage is not None, 'Stage required')
            prior = json.loads(args.prior.read_text()) if args.prior else None
            prepare(args.stage, profile, args.local_dir, args.freeze, prior)
            print(json.dumps({'stage':args.stage, 'planned_model_calls':40, 'new_model_calls':0}))
            return 0
        require(args.ci is not None and canonical(profile) == canonical(load(args.local_dir,args.freeze)['profile']),
                'Exact connection and CI required')
        os.environ.update(FOLSOM_PROXY_API_BASE=profile['api_base'], FOLSOM_PROXY_KEY_FILE=connection['api_key_file'],
                          FOLSOM_PROXY_INFERENCE_ENABLED='1')
        result = run(args.local_dir, args.freeze, json.loads(args.ci.read_text()))
    print(json.dumps({k:result[k] for k in ('stage','stage_passed','completed_model_calls','raw_correct','final_correct','failure_observation')}))
    return 0 if result['stage_passed'] else 2


if __name__ == '__main__':
    raise SystemExit(main())
