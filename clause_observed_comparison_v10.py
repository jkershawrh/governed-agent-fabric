"""Repeated development comparison using bounded worker observations."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import time
import clause_context_experiment_v9 as candidate
import clause_transport_observation_v1 as observer
import clause_transport_probe_v1 as probe
from clause_decision_experiment_v8 import require, sha, encoded, exclusive, timestamp

ROOT = Path(__file__).resolve().parent
CLAIM_ROOT = ROOT.parent / '.clause-decision-experiment-claims'
IDENTITY = 'clause-observed-comparison-v10'
require_ready = probe.require_ready
PREREQUISITES = {
    'evidence/clause-transport-probe-v1/pre-run-freeze.json': 'b2e6e41adb9a94fc65a77886394ae2cf035534a7eb0d607a095c3e3b59d8d283',
    'evidence/clause-transport-probe-v1/results/summary.json': 'b7a9eb8c65a6e9f45c334441c899d4f26c611f337eee6727bffe6d407b6c74be',
    'evidence/clause-transport-probe-v1/results/result.json': '06b78811a5064c8b4d20b10365c4347e6df6ad24afcdf89756532d1c59bbed72',
    'evidence/clause-transport-probe-v1/results/claim.json': '39278db5859d59d61d852e1e74d84b81ab09987192bfd96859e396cee7f70c49',
    'evidence/clause-transport-probe-v1/results/integrity-check.json': '1656d51de81abfcbcd1fe9f2b437b606cdaefb713726b7c5c8458b3e157f23bb',
    'evidence/clause-context-v9/results/summary.json': 'e3f369095f80d74799c708fccc97aa871f01bce257b8a8cb78278f6c30bfea4d',
    'evidence/clause-context-v9/pre-run-freeze.json': '207c0e5eb5e1c3069f4ca789f7a1a16ca48b3ae41f47c8b4933a9a64ed84fa0b'}


def now():
    return datetime.now(timezone.utc).isoformat()


def canonical(value):
    return json.dumps(value, sort_keys=True, allow_nan=False)


def verify_prerequisites():
    candidate.verify_prerequisite()
    for name, pin in PREREQUISITES.items():
        require(sha(ROOT/name) == pin, 'Historical prerequisite changed')
    for name in ('evidence/clause-transport-probe-v1/pre-run-freeze.json',
                 'evidence/clause-context-v9/pre-run-freeze.json'):
        frozen = json.loads((ROOT/name).read_text())
        require(all(sha(ROOT/n) == pin for n,pin in frozen['source_sha256'].items()),
                'Prerequisite source changed')


def source_hashes():
    names = ['clause_observed_comparison_v10.py', 'tests/test_clause_observed_comparison_v10.py',
             'docs/clause-observed-comparison-v10.md'] + list(PREREQUISITES)
    return {**probe.source_hashes(), **{n:sha(ROOT/n) for n in names}}


def freeze_record(plan, at):
    timestamp(at)
    profile = plan['profile']
    require(plan == candidate.plan_for(profile), 'Exact development plan changed')
    return {'schema_version': IDENTITY, 'at': at, 'source_sha256': source_hashes(),
            'plan_sha256': hashlib.sha256(encoded(plan)).hexdigest(),
            'cases_sha256': candidate.pipeline.digest(plan['cases']),
            'profile_sha256': candidate.pipeline.digest(profile),
            'profile': {k:v for k,v in profile.items() if k != 'api_base'},
            'destination_sha256': hashlib.sha256(profile['api_base'].encode()).hexdigest(),
            'planned_cases':18, 'planned_model_calls':36, 'planned_baseline_decisions':18,
            'completion_gap_seconds':31, 'worker_deadline_seconds':40, 'automatic_retries':0,
            'authorizes_execution':False}


def prepare(profile, local, freeze):
    local, freeze = Path(local), Path(freeze)
    if local.exists() or freeze.exists() or (CLAIM_ROOT/(IDENTITY+'.json')).exists():
        raise FileExistsError('Study already prepared or consumed')
    verify_prerequisites()
    plan = candidate.plan_for(profile)
    record = freeze_record(plan, now())
    local.mkdir(parents=True, mode=0o700)
    exclusive(local/'plan.json', encoded(plan))
    freeze.parent.mkdir(parents=True, exist_ok=True)
    exclusive(freeze, encoded(record))
    return record


def load(local, freeze):
    verify_prerequisites()
    record = json.loads(Path(freeze).read_text())
    raw = (Path(local)/'plan.json').read_bytes()
    plan = json.loads(raw)
    require(hashlib.sha256(raw).hexdigest() == record.get('plan_sha256'), 'Plan bytes changed')
    require(canonical(record) == canonical(freeze_record(plan, record.get('at'))),
            'Frozen study contract or source changed')
    return plan


def validated_observation(data, profile, arm, value):
    require(isinstance(value, dict) and set(value) == {'outcome','result','diagnostics'}, 'Observation fields changed')
    if value['outcome'] == 'completed':
        require(value['diagnostics'] is None, 'Completed diagnostic conflict')
        candidate.validate_result(data, profile, arm, value['result'])
        return value
    info = value['diagnostics']
    require(value['result'] is None and isinstance(info, dict) and set(info) == {
            'phase','category','http_status','completion_delivery'}, 'Failure fields changed')
    if info['category'] in observer.WORKER_CATEGORIES:
        require(info['phase'] in observer.PHASES, 'Unknown worker phase')
        count = observer.PHASES.index(info['phase'])+1
        events = [{'event':'phase','phase':p} for p in observer.PHASES[:count]]
        events.append({'event':'failure','diagnostics':info})
        decoded = observer.decode_worker(''.join(json.dumps(e)+'\n' for e in events), 2, data, profile, arm)
        require(decoded == value, 'Invalid bounded failure observation')
    else:
        require(value == observer.uncertain(info['category'],info['phase'],value['outcome']), 'Uncertainty fields changed')
        require((value['outcome'] == 'deadline_exceeded' and info['category'] == 'worker_deadline'
                 and info['phase'] in ('unknown',)+observer.PHASES)
                or (value['outcome'] == 'adapter_failure' and info['phase'] == 'unknown'
                    and info['category'] in {'worker_launch_error','invalid_worker_protocol'}), 'Unknown failure category')
    return value


def execute_one(data, profile, arm):
    value = observer.run_worker(data, profile, arm)
    try:
        return validated_observation(data, profile, arm, value)
    except Exception:
        return observer.uncertain('invalid_worker_protocol')


def summarize(plan, rows):
    require(isinstance(rows, list) and 0 < len(rows) <= 36, 'Missing or extra rows')
    selected = {c['id']:c for c in plan['cases']}
    legacy = []
    for row in rows:
        require(isinstance(row, dict) and set(row) == {'case_id','arm','started_at','finished_at',
                'outcome','result','diagnostics'} and row['case_id'] in selected
                and row['arm'] in candidate.PROCEDURES, 'Journal fields changed')
        observation = {k:row[k] for k in ('outcome','result','diagnostics')}
        validated_observation(selected[row['case_id']]['input'],plan['profile'],row['arm'],observation)
        error = None if row['diagnostics'] is None else row['diagnostics']['category']
        legacy.append(dict({k:v for k,v in row.items() if k != 'diagnostics'}, error_type=error))
    result = candidate.summarize(plan, legacy)
    result.update(schema_version=IDENTITY+'-summary', rows_sha256=candidate.pipeline.digest(rows),
                  failure_observation=rows[-1]['diagnostics'],
                  scope='Repeated paired exposed development with observed worker; not fresh qualification, reliability, scale, value or learning transfer')
    return result


def claim(local, freeze, head):
    if (CLAIM_ROOT/(IDENTITY+'.json')).exists():
        raise FileExistsError('Study attempt already consumed')
    load(local, freeze)
    require(isinstance(head,str) and re.fullmatch('[a-f0-9]{40}',head), 'Invalid commit identity')
    marker = {'schema_version':IDENTITY+'-started','at':now(),'freeze_sha256':sha(freeze),
              'head_sha':head,'attempt_consumed':True,'automatic_retries':0}
    require(timestamp(marker['at']) >= timestamp(json.loads(Path(freeze).read_text())['at']), 'Claim predates freeze')
    CLAIM_ROOT.mkdir(parents=True, exist_ok=True, mode=0o700)
    exclusive(CLAIM_ROOT/(IDENTITY+'.json'), encoded(marker))
    exclusive(Path(local)/'experiment-started.json', encoded(marker))
    return marker


def run(local, freeze, ci):
    local = Path(local)
    plan = load(local, freeze)
    head = require_ready(freeze, ci)
    candidate.proxy.credentials(plan['profile'])
    claim(local, freeze, head)
    exclusive(local/'trials.jsonl', b'')
    selected = {c['id']:c for c in plan['cases']}
    last_finished = None
    for index,slot in enumerate(plan['slots']):
        if last_finished is not None:
            time.sleep(max(0,31-(time.monotonic()-last_finished)))
        load(local, freeze)
        row = {'case_id':slot['case_id'],'arm':slot['arm'],'started_at':now()}
        row.update(execute_one(selected[slot['case_id']]['input'],plan['profile'],slot['arm']))
        row['finished_at'] = now()
        last_finished = time.monotonic()
        if row['outcome'] == 'completed' and (timestamp(row['finished_at'])-timestamp(row['started_at'])).total_seconds() > 40:
            row.update(observer.uncertain('worker_deadline','validation','deadline_exceeded'))
        with (local/'trials.jsonl').open('a') as stream:
            stream.write(json.dumps(row)+'\n');stream.flush();os.fsync(stream.fileno())
        print(json.dumps({'recorded_slots':index+1,'planned_slots':36,'arm':slot['arm'],
                          'outcome':row['outcome'],'diagnostics':row['diagnostics']}),flush=True)
        if row['outcome'] != 'completed':
            break
    result,_,_ = audit(local,freeze)
    exclusive(local/'summary.json',encoded(result))
    return result


def audit(local, freeze):
    local = Path(local);plan=load(local,freeze)
    marker = json.loads((local/'experiment-started.json').read_text())
    require(isinstance(marker,dict) and set(marker) == {'schema_version','at','freeze_sha256','head_sha',
            'attempt_consumed','automatic_retries'} and marker['schema_version'] == IDENTITY+'-started'
            and marker == json.loads((CLAIM_ROOT/(IDENTITY+'.json')).read_text())
            and marker['freeze_sha256'] == sha(freeze) and marker['attempt_consumed'] is True
            and type(marker['automatic_retries']) is int and marker['automatic_retries'] == 0
            and isinstance(marker['head_sha'],str) and re.fullmatch('[a-f0-9]{40}',marker['head_sha']), 'Claim changed')
    require(timestamp(marker['at']) >= timestamp(json.loads(Path(freeze).read_text())['at']), 'Claim predates freeze')
    rows = [json.loads(line) for line in (local/'trials.jsonl').read_text().splitlines()]
    require(all(timestamp(r['started_at']) >= timestamp(marker['at']) for r in rows), 'Trial predates claim')
    return summarize(plan,rows),rows,marker


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=('freeze','run','audit'))
    parser.add_argument('--local-dir',type=Path,required=True)
    parser.add_argument('--freeze',type=Path,required=True)
    parser.add_argument('--connection',type=Path)
    parser.add_argument('--ci',type=Path)
    parser.add_argument('--output-dir',type=Path)
    args=parser.parse_args()
    if args.mode == 'audit':
        require(args.output_dir is not None,'Audit output directory required')
        result,rows,marker=audit(args.local_dir,args.freeze)
        args.output_dir.mkdir(parents=True,exist_ok=False)
        exclusive(args.output_dir/'summary.json',encoded(result))
        exclusive(args.output_dir/'experiment-started.json',encoded(marker))
        exclusive(args.output_dir/'trials.jsonl',''.join(json.dumps(r)+'\n' for r in rows).encode())
        print(json.dumps({'stage_passed':result['stage_passed'],'completed_model_calls':result['completed_model_calls']}))
        return 0
    require(args.connection is not None,'Private connection required')
    connection=json.loads(args.connection.read_text())
    profile={k:connection[k] for k in ('id','api_base','model','system_fingerprint')}
    profile['id']+='-evidence-128';profile.update(max_tokens=128,timeout_seconds=30)
    require(profile['model']=='qwen3-4b-instruct-2507-cpu' and profile['system_fingerprint']=='b11610-091b6a7fc',
            'Selected pilot identity changed')
    if args.mode == 'freeze':
        record=prepare(profile,args.local_dir,args.freeze)
        print(json.dumps({'planned_model_calls':record['planned_model_calls'],'candidate_calls':0}))
        return 0
    require(args.ci is not None and profile==load(args.local_dir,args.freeze)['profile'],'CI or matching connection missing')
    os.environ.update(FOLSOM_PROXY_API_BASE=profile['api_base'],FOLSOM_PROXY_KEY_FILE=connection['api_key_file'],
                      FOLSOM_PROXY_INFERENCE_ENABLED='1')
    result=run(args.local_dir,args.freeze,json.loads(args.ci.read_text()))
    print(json.dumps({'stage_passed':result['stage_passed'],'arm_statistics':result['arm_statistics'],
                      'failure_observation':result['failure_observation']}))
    return 0 if result['stage_passed'] else 2


if __name__ == '__main__':
    raise SystemExit(main())
