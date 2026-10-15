"""One authored mechanics diagnostic; no retry and no quality promotion."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import time
import clause_transport_observation_v1 as observer
from clause_decision_experiment_v8 import require, sha, encoded, exclusive, timestamp

ROOT = Path(__file__).resolve().parent
CLAIM_ROOT = ROOT.parent / '.clause-decision-experiment-claims'
IDENTITY = 'clause-transport-probe-v1'
DATA = {'category': 'Notice Period To Terminate Renewal',
        'excerpt': 'The initial term is six months. This agreement renews for successive six-month terms unless either party gives written notice of non-renewal at least forty-five days before the current term expires.'}


def now():
    return datetime.now(timezone.utc).isoformat()


def source_hashes():
    names = ['clause_transport_observation_v1.py', 'tests/test_clause_transport_observation_v1.py',
             'docs/clause-transport-observation-v1.md', 'clause_transport_probe_v1.py',
             'tests/test_clause_transport_probe_v1.py', 'docs/clause-transport-probe-v1.md']
    return {**observer.candidate.source_hashes(), **{n: sha(ROOT/n) for n in names}}


def record_for(profile, at):
    observer.candidate.validate_profile(profile)
    timestamp(at)
    return {'schema_version': IDENTITY, 'at': at, 'source_sha256': source_hashes(),
            'profile': {k:v for k,v in profile.items() if k != 'api_base'},
            'profile_sha256': observer.candidate.pipeline.digest(profile),
            'destination_sha256': hashlib.sha256(profile['api_base'].encode()).hexdigest(),
            'input': DATA, 'arm': 'treatment',
            'messages_sha256': observer.candidate.pipeline.digest(observer.candidate.build_messages(DATA, 'treatment')),
            'planned_worker_slots': 1, 'max_catalog_requests': 1, 'max_completion_requests': 1,
            'worker_deadline_seconds': 40, 'automatic_retries': 0,
            'authored_expectation': {'decision':'relevant','fact':'forty-five days'},
            'qualifies_task_quality': False, 'authorizes_execution': False}


def prepare(profile, freeze):
    record = record_for(profile, now())
    Path(freeze).parent.mkdir(parents=True, exist_ok=True)
    exclusive(freeze, encoded(record))
    return record


def load(profile, freeze):
    record = json.loads(Path(freeze).read_text())
    require(json.dumps(record, sort_keys=True, allow_nan=False) == json.dumps(
            record_for(profile, record.get('at')), sort_keys=True, allow_nan=False), 'Diagnostic freeze or source changed')
    return record


def require_ready(freeze, ci):
    try:
        observer.candidate.previous.require_committed(freeze)
        head = subprocess.run(['git','rev-parse','HEAD'], cwd=ROOT, capture_output=True,
                              text=True, check=True).stdout.strip()
        require(isinstance(ci, dict) and ci.get('headSha') == head and ci.get('status') == 'completed'
                and ci.get('conclusion') == 'success', 'Exact-head CI has not passed')
        require(0 <= (datetime.now(timezone.utc)-timestamp(ci.get('observed_at'))).total_seconds() <= 86400,
                'CI observation is missing, future or stale')
        require(isinstance(ci.get('url'), str) and ci['url'].startswith(
                'https://github.com/jkershawrh/governed-agent-fabric/actions/runs/'), 'CI origin mismatch')
    except Exception:
        raise ValueError('Committed freeze and successful exact-head CI are required') from None
    return head


def safe_observation(value, profile):
    try:
        require(isinstance(value, dict) and set(value) == {'outcome','result','diagnostics'}, 'Observation fields')
        if value['outcome'] == 'completed':
            require(value['diagnostics'] is None, 'Completed diagnostic conflict')
            observer.candidate.validate_result(DATA, profile, 'treatment', value['result'])
            return value
        info = value['diagnostics']
        require(value['result'] is None and isinstance(info, dict) and set(info) == {
                'phase','category','http_status','completion_delivery'}, 'Failure fields')
        if info['category'] in observer.WORKER_CATEGORIES:
            count = observer.PHASES.index(info['phase']) + 1
            events = [{'event':'phase','phase':p} for p in observer.PHASES[:count]]
            events.append({'event':'failure','diagnostics':info})
            decoded = observer.decode_worker(''.join(json.dumps(e)+'\n' for e in events), 2, DATA, profile, 'treatment')
            require(decoded == value, 'Invalid failure observation')
            return decoded
        expected = observer.uncertain(info['category'], info['phase'], value['outcome'])
        require(value == expected, 'Invalid uncertainty fields')
        require((value['outcome'] == 'deadline_exceeded' and info['category'] == 'worker_deadline'
                 and info['phase'] in ('unknown',)+observer.PHASES)
                or (value['outcome'] == 'adapter_failure' and info['phase'] == 'unknown'
                    and info['category'] in {'worker_launch_error','invalid_worker_protocol'}), 'Unknown failure')
        return value
    except Exception:
        return observer.uncertain('invalid_worker_protocol')


def summary(observation):
    complete = observation['outcome'] == 'completed'
    info = observation['diagnostics']
    result = observation['result'] if complete else None
    return {'planned_worker_slots': 1, 'completed_model_calls': int(complete), 'automatic_retries': 0,
            'mechanics': 'GREEN' if complete else 'RED',
            'observation_scope': 'Local software observation; no provider acknowledgement or historical root-cause proof',
            'diagnostics': info,
            'authored_sanity_decision_matches': result['answer']['decision'] == 'relevant' if complete else None,
            'qualifies_task_quality': False, 'authorizes_execution': False}


def run(profile, freeze, local, ci):
    load(profile, freeze)
    head = require_ready(freeze, ci)
    observer.candidate.proxy.credentials(profile)
    local = Path(local)
    local.mkdir(parents=True, mode=0o700)  # Refuse any existing output directory.
    CLAIM_ROOT.mkdir(parents=True, exist_ok=True, mode=0o700)
    claim = {'identity': IDENTITY, 'at': now(), 'freeze_sha256': sha(freeze),
             'head_sha': head, 'attempt_consumed': True, 'automatic_retries': 0}
    exclusive(CLAIM_ROOT/(IDENTITY+'.json'), encoded(claim))
    exclusive(local/'claim.json', encoded(claim))
    started_at, started = now(), time.monotonic()
    observation = safe_observation(observer.run_worker(DATA, profile, 'treatment'), profile)
    row = {'freeze_sha256': sha(freeze), 'head_sha': head, 'started_at': started_at, 'finished_at': now(),
           'elapsed_seconds': time.monotonic()-started, 'observation': observation}
    exclusive(local/'result.json', encoded(row))
    result = audit(profile, freeze, local)
    exclusive(local/'summary.json', encoded(result))
    return result


def audit(profile, freeze, local):
    load(profile, freeze)
    claim = json.loads((Path(local)/'claim.json').read_text())
    require(claim == json.loads((CLAIM_ROOT/(IDENTITY+'.json')).read_text()) and set(claim) == {
            'identity','at','freeze_sha256','head_sha','attempt_consumed','automatic_retries'}
            and claim['identity'] == IDENTITY and claim['freeze_sha256'] == sha(freeze)
            and claim['attempt_consumed'] is True and type(claim['automatic_retries']) is int
            and claim['automatic_retries'] == 0, 'Claim changed')
    row = json.loads((Path(local)/'result.json').read_text())
    require(set(row) == {'freeze_sha256','head_sha','started_at','finished_at','elapsed_seconds','observation'}
            and row['freeze_sha256'] == sha(freeze) and row['head_sha'] == claim['head_sha'], 'Result binding changed')
    require(timestamp(claim['at']) >= timestamp(json.loads(Path(freeze).read_text())['at'])
            and timestamp(claim['at']) <= timestamp(row['started_at']) <= timestamp(row['finished_at']), 'Time order changed')
    require(type(row['elapsed_seconds']) in (int,float) and math.isfinite(row['elapsed_seconds'])
            and row['elapsed_seconds'] >= 0, 'Invalid duration')
    require(safe_observation(row['observation'], profile) == row['observation'], 'Invalid retained observation')
    return summary(row['observation'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('freeze','run','audit'))
    parser.add_argument('--connection', type=Path, required=True)
    parser.add_argument('--freeze', type=Path, required=True)
    parser.add_argument('--local-dir', type=Path)
    parser.add_argument('--ci', type=Path)
    args = parser.parse_args()
    connection = json.loads(args.connection.read_text())
    profile = {k:connection[k] for k in ('id','api_base','model','system_fingerprint')}
    profile['id'] += '-evidence-128'
    profile.update(max_tokens=128, timeout_seconds=30)
    require(profile['model'] == 'qwen3-4b-instruct-2507-cpu'
            and profile['system_fingerprint'] == 'b11610-091b6a7fc', 'Selected pilot changed')
    if args.mode == 'freeze':
        result = prepare(profile, args.freeze)
        print(json.dumps({'frozen': True, 'source_files':len(result['source_sha256'])}))
        return 0
    require(args.local_dir is not None, 'Local result path required')
    if args.mode == 'audit':
        print(json.dumps(audit(profile, args.freeze, args.local_dir), indent=2))
        return 0
    require(args.ci is not None, 'CI evidence required')
    os.environ.update(FOLSOM_PROXY_API_BASE=profile['api_base'],
                      FOLSOM_PROXY_KEY_FILE=connection['api_key_file'], FOLSOM_PROXY_INFERENCE_ENABLED='1')
    result = run(profile, args.freeze, args.local_dir, json.loads(args.ci.read_text()))
    print(json.dumps(result, indent=2))
    return 0 if result['mechanics'] == 'GREEN' else 2


if __name__ == '__main__':
    raise SystemExit(main())
