"""One-attempt, adoption-gated public evaluation; never grants product authority."""
from collections import Counter
from datetime import datetime, timezone
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import time

from jsonschema import Draft202012Validator
import clause_confirmation as inventory
import clause_decision as clause
import clause_live_v6 as candidate
import clause_reference_v2 as refs
import workload_pipeline as pipeline
from scripts.run_clause_requirements_v2 import binding
from scripts.run_three_way_qualification_v1 import execute

ROOT = Path(__file__).resolve().parent
INVENTORY_ROOT = ROOT.parent
CLAIM_ROOT = INVENTORY_ROOT/'.clause-confirmation-claims'
PROBE_REVISION = 'ede0448ef11937d13ba722825568d6a0e1a75611'
PROBE_FREEZE = 'evidence/clause-probe-v6/pre-run-freeze.json'
PROBE_PINS = {PROBE_FREEZE: '8999fff110095c17dc3cc663980b51ecf56ce4a46bd3bad8701a2cd889605e22',
    'evidence/clause-probe-v6/results/summary.json': '099d795df681d05c520e0cab8a3db8761364914aaf8f89b977f38baf48e0997e',
    'evidence/clause-probe-v6/results/trials.jsonl': '6e43590af2b77a5136cf5f876fa5890cbe1b9bc053c8c8b2a4504f6dcd961a34',
    'evidence/clause-probe-v6/results/diagnostic-started.json': 'b7bf6ee0cb32a202ed161fdd794bd39b806ac254549b2104308b711971c01a5a'}
SOURCES = ['fresh_clause_runner_v2.py', 'scripts/run_fresh_clause_v2.py',
           'scripts/run_three_way_qualification_v1.py', 'scripts/run_clause_requirements_v2.py',
           'clause_confirmation.py', 'reference_review.py',
           'tests/test_fresh_clause_runner_v2.py', 'tests/test_clause_reference_v2.py',
           'docs/fresh-clause-evaluation-v2.md', 'docs/fresh-clause-runner-v2.md',
           'docs/clause-reference-v2.md']


def require(ok, message):
    if not ok: raise ValueError(message)


def file_hash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def encoded(value):
    return (json.dumps(value, indent=2)+'\n').encode()


def source_hashes():
    return {**pipeline.sources(), **{n:file_hash(ROOT/n) for n in SOURCES}}


def timestamp(value):
    parsed = datetime.fromisoformat(value.replace('Z', '+00:00'))
    require(parsed.utcoffset() is not None, 'Timestamp lacks timezone')
    return parsed


def exclusive(path, raw):
    fd = os.open(path, os.O_WRONLY|os.O_CREAT|os.O_EXCL, 0o600)
    with os.fdopen(fd, 'wb') as stream: stream.write(raw)


def _audit_frozen_probe(local):
    """Read-only reconstruction with the original code; no transport invocation."""
    archive = subprocess.run(['git','archive','--format=tar',PROBE_REVISION], cwd=ROOT,
                             capture_output=True, check=True).stdout
    with tempfile.TemporaryDirectory(prefix='fabric-probe-audit-') as directory:
        with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
            members = tar.getmembers()
            require(all(not Path(m.name).is_absolute() and '..' not in Path(m.name).parts
                        and (m.isfile() or m.isdir()) for m in members), 'Unsafe archive member')
            tar.extractall(directory, members=members)
        # The fixed committed source is trusted local code. Do not run arbitrary
        # revisions, shells, deployment commands, or model requests here.
        program = """import json,sys
from pathlib import Path
import clause_probe_v6 as p
import workload_pipeline as w
p.CLAIM_ROOT=Path(sys.argv[2])
s,r,m=p.audit(Path(sys.argv[1]),Path(sys.argv[3]))
b=p.load(Path(sys.argv[1]),Path(sys.argv[3]))
print(json.dumps({'summary':s,'report':r,'marker':m,'profile':b[0]['plan']['workloads'][1]['candidates'][0]['profile']}))
"""
        process = subprocess.run([sys.executable,'-c',program,str(Path(local).resolve()),
            str((INVENTORY_ROOT/'.clause-diagnostic-claims').resolve()),
            str(Path(directory)/PROBE_FREEZE)], cwd=directory, capture_output=True, text=True, timeout=60)
        require(process.returncode == 0, 'Historical probe audit failed at its frozen revision')
        return json.loads(process.stdout)


def verify_probe(local):
    for name, pin in PROBE_PINS.items():
        require(file_hash(ROOT/name) == pin, 'Pinned live probe evidence changed')
    frozen = json.loads((ROOT/PROBE_FREEZE).read_text())
    # Reference dispatch changed after this probe. All pre-existing inference,
    # prompt, checker and baseline components must retain their exact bytes.
    old_sources = frozen['source_sha256']
    for name in pipeline.sources():
        if name in {'workload_pipeline.py','clause_reference_v2.py'}: continue
        require(name in old_sources and file_hash(ROOT/name) == old_sources[name],
                'Selected inference component changed since the live probe')
    result = _audit_frozen_probe(local)
    summary, report, marker = result['summary'], result['report'], result['marker']
    values = {'summary.json':encoded(summary), 'diagnostic-started.json':encoded(marker),
              'trials.jsonl':''.join(json.dumps(r)+'\n' for r in report['trials']).encode()}
    for name, raw in values.items():
        require(hashlib.sha256(raw).hexdigest() == PROBE_PINS['evidence/clause-probe-v6/results/'+name],
                'Historical probe reconstruction differs from retained evidence')
    require(summary['stage_passed'] is True and len(report['trials']) == 18,
            'Complete passing live probe required')
    require(pipeline.digest(result['profile']) == frozen['profile_sha256'], 'Probe profile changed')
    return {'profile':result['profile'], 'receipt':{'frozen_revision':PROBE_REVISION,
            'evidence_sha256':dict(PROBE_PINS), 'report_sha256':pipeline.digest(report),
            'last_finished_at':max(r['finished_at'] for r in report['trials'])}}


def bundles_for(stage, profile):
    require(stage in ('qualification','confirmation'), 'Unknown stage')
    cases = refs.load_references()['cohorts'][stage]
    require(len(cases) == 40 and len({c['id'] for c in cases}) == 40, 'Forty unique cases required')
    return [pipeline.freeze(refs.plan_for(case, profile)) for case in cases]


def validate_bundles(stage, bundles):
    require(isinstance(bundles,list) and len(bundles) == 40, 'Forty complete plans required')
    try: profile = bundles[0]['plan']['workloads'][1]['candidates'][0]['profile']
    except (KeyError,IndexError,TypeError): raise ValueError('Invalid stage plan') from None
    wanted = bundles_for(stage, profile)
    # Freeze timestamps are not plan identity; every executable binding is.
    for got, expected in zip(bundles, wanted):
        for key in ('schema_version','plan','plan_sha256','source_sha256_by_file'):
            require(pipeline.digest(got.get(key)) == pipeline.digest(expected[key]),
                    'Ordered stage plan, source, reference or profile changed')


def prerequisite(stage, probe_local, prior):
    selected = verify_probe(probe_local)
    if stage == 'qualification':
        require(prior is None, 'Qualification cannot have a stage predecessor')
        return selected
    require(stage == 'confirmation' and prior is not None and len(prior) == 2,
            'Confirmation requires complete passing qualification')
    previous = json.loads(Path(prior[1]).read_text())
    require(previous.get('stage') == 'qualification', 'Only qualification can precede confirmation')
    summary, report, _ = audit(Path(prior[0]), Path(prior[1]), probe_local)
    require(summary['stage_passed'] is True, 'Qualification did not pass all forty cases')
    require(previous['runtime_profile_sha256'] == pipeline.digest(selected['profile']),
            'Selected runtime profile changed')
    return {'profile':selected['profile'], 'receipt':{'probe':selected['receipt'],
            'qualification_freeze_sha256':file_hash(prior[1]),
            'summary_sha256':pipeline.digest(summary), 'report_sha256':pipeline.digest(report),
            'last_finished_at':max(r['finished_at'] for r in report['trials'])}}


def record_for(stage, local, raw, exposure, selected, prior):
    references = refs.load_references()
    return {'schema_version':'fabric.fresh-clause-freeze/v2', 'stage':stage,
            'source_sha256':source_hashes(), 'reference_adoption_sha256':refs.ADOPTION_SHA256,
            'owner_approval_sha256':refs.APPROVAL_SHA256,
            'cases_sha256':pipeline.digest(references['cohorts'][stage]),
            'local_directory_sha256':pipeline.digest(str(Path(local).resolve())),
            'local_bundles_sha256':hashlib.sha256(raw).hexdigest(),
            'runtime_profile_sha256':pipeline.digest(selected['profile']),
            'prerequisite':selected['receipt'],
            'prior':None if prior is None else [str(Path(p).resolve()) for p in prior],
            'exposure_inventory_sha256':pipeline.digest(exposure),
            'planned_model_calls':40, 'planned_baseline_decisions':40,
            'minimum_seconds_after_completion':31, 'authorizes_execution':False}


def prepare(stage, local, frozen, probe_local, *, prior=None):
    # Fail before historical reconstruction or creating files when unadopted.
    refs.load_references()
    selected = prerequisite(stage, probe_local, prior)
    local, frozen = Path(local), Path(frozen)
    if local.exists() or frozen.exists(): raise FileExistsError('Stage already frozen')
    bundles = bundles_for(stage, selected['profile']); validate_bundles(stage,bundles)
    ids = {b['plan']['workloads'][0]['cases'][0]['id'] for b in bundles}
    exposure = inventory.verify_unused(INVENTORY_ROOT, ids)
    raw = encoded(bundles)
    record = record_for(stage,local,raw,exposure,selected,prior)
    record['at'] = datetime.now(timezone.utc).isoformat()
    local.mkdir(mode=0o700, parents=True, exist_ok=False)
    exclusive(local/'bundles.json',raw); exclusive(local/'exposure-inventory.json',encoded(exposure))
    frozen.parent.mkdir(parents=True,exist_ok=True); exclusive(frozen,encoded(record))
    return record


def load(local, frozen, probe_local):
    local, frozen = Path(local), Path(frozen)
    refs.load_references()
    record = json.loads(frozen.read_text()); raw = (local/'bundles.json').read_bytes()
    selected = prerequisite(record.get('stage'),probe_local,record.get('prior'))
    exposure = json.loads((local/'exposure-inventory.json').read_text())
    wanted = record_for(record['stage'],local,raw,exposure,selected,record.get('prior'))
    wanted['at'] = record.get('at'); timestamp(wanted['at'])
    require(pipeline.digest(wanted) == pipeline.digest(record), 'Frozen stage binding changed')
    bundles = json.loads(raw); validate_bundles(record['stage'],bundles)
    require(pipeline.digest(bundles[0]['plan']['workloads'][1]['candidates'][0]['profile'])
            == record['runtime_profile_sha256'], 'Frozen profile changed')
    return bundles, record


def require_committed(frozen, record):
    try:
        relative = Path(frozen).resolve().relative_to(ROOT.resolve())
        pins = {**record['source_sha256'],str(relative):file_hash(frozen)}
        if 'reference_adoption_sha256' in record:
            adoption = Path(refs.ADOPTION_PATH).resolve().relative_to(ROOT.resolve())
            pins[str(adoption)] = record['reference_adoption_sha256']
        for name, pin in pins.items():
            result = subprocess.run(['git','show','HEAD:'+name], cwd=ROOT, capture_output=True)
            require(result.returncode == 0 and hashlib.sha256(result.stdout).hexdigest() == pin,
                    'Freeze and every bound source must be committed unchanged before access')
    except ValueError:
        raise ValueError('Freeze and every bound source must be committed unchanged before access') from None


def claim(local, frozen, bundles, record):
    ids = sorted(b['plan']['workloads'][0]['cases'][0]['id'] for b in bundles)
    case_hash = pipeline.digest(ids)
    marker = {'schema_version':'fabric.confirmation-access-started/v1',
              'at':datetime.now(timezone.utc).isoformat(), 'freeze_sha256':file_hash(frozen),
              'stage':record['stage'], 'case_ids':ids, 'cases_sha256':case_hash,
              'cohort_consumed_for_fresh_selection':True, 'planned_model_trials':40,
              'automatic_retries':0, 'authorizes_execution':False}
    CLAIM_ROOT.mkdir(mode=0o700,parents=True,exist_ok=True)
    for path in (CLAIM_ROOT/(case_hash+'.json'),Path(local)/'access-started.json'):
        exclusive(path,encoded(marker))
    return marker


def complete(row, live):
    valid = bool(row and row['outcome'] == 'completed'
                 and type(row.get('local_elapsed_seconds')) in (int,float)
                 and 0 <= row['local_elapsed_seconds'] <= 40
                 and Draft202012Validator(clause.SCHEMA).is_valid(row.get('output')))
    if valid and live:
        values = [row.get('usage',{}).get(k) for k in ('prompt_tokens','completion_tokens','total_tokens')]
        valid = (all(type(v) is int and v >= 0 for v in values)
                 and 1 <= values[2] <= 4096 and values[0]+values[1] == values[2] and values[1] <= 128
                 and type(row.get('model_calls')) is int and row['model_calls'] == 1
                 and type(row.get('model_calls_attempted')) is int and row['model_calls_attempted'] == 1)
    return valid


def mechanical_result(result):
    return len(result['trials']) == 2 and all(complete(r,r['workload_id']=='model-v6') for r in result['trials'])


def summarize(report, bundles, stage):
    expected = {(w['cases'][0]['id'],w['id'],w['candidates'][0]['id']):w
                for b in bundles for w in b['plan']['workloads']}
    require(len(expected) == 80 and len(bundles) == 40, 'Planned denominator changed')
    rows = {}
    for row in report['trials']:
        key = (row['case_id'],row['workload_id'],row['candidate_id'])
        require(key in expected and key not in rows, 'Unknown or duplicate decision')
        w = expected[key]; case = w['cases'][0]; live = w['candidates'][0]['kind'] == 'live-model'
        require(row['binding_sha256'] == pipeline.digest(binding(w)) and type(row['trial']) is int
                and row['trial'] == 1 and type(row['automatic_retries']) is int
                and row['automatic_retries'] == 0, 'Trial binding or retries changed')
        require(timestamp(row['finished_at']) >= timestamp(row['started_at']), 'Negative trial duration')
        if 'output' in row: require(row.get('output_sha256') == pipeline.digest(row['output']), 'Output changed')
        if row['outcome'] == 'completed':
            require(row['quality'] == ('GREEN' if row['output'] == case['reference'] else 'RED'), 'Reference grade changed')
            if live:
                profile = w['candidates'][0]['profile']
                require(row.get('reported_model') == profile['model'] and
                        row.get('reported_system_fingerprint') == profile['system_fingerprint'], 'Runtime identity changed')
                for name, value in candidate.check(case['input'],row['model_evidence']).items():
                    require(pipeline.digest(row.get('output') if name == 'answer' else row.get(name))
                            == pipeline.digest(value), 'Source trace changed')
            else: require(row['output'] == clause.baseline(case['input']), 'Deterministic baseline changed')
        rows[key] = row
    require(list(rows) == list(expected)[:len(rows)], 'Decisions are not the ordered planned prefix')
    require(report['planned_cases'] == 40 and report['planned_decisions'] == 80
            and report['unrun_decisions'] == 80-len(rows)
            and type(report['visited_cases']) is int and 0 <= report['visited_cases'] <= 40
            and report['unrun_cases'] == 40-report['visited_cases']
            and (not rows or report['visited_cases'] >= (len(rows)+1)//2)
            and report['automatic_retries'] == 0 and report['minimum_seconds_after_completion'] == 31,
            'Report denominator or execution limits changed')
    groups, details = {}, []; all_complete = True
    beneficial = harmful = recoveries = 0
    for key,w in expected.items():
        row = rows.get(key); case = w['cases'][0]; live = w['candidates'][0]['kind'] == 'live-model'
        mechanical = complete(row,live); all_complete = all_complete and mechanical
        correct = bool(mechanical and row['output'] == case['reference'])
        raw_correct = bool(mechanical and (row['raw_model_answer'] if live else row['output']) == case['reference'])
        review = correct and row['output']['decision'] == 'needs_review'
        disposition = ('correct_review_request' if review else 'accepted_completion' if correct else
                       'unrun' if row is None else 'mechanical_failure' if not mechanical else
                       'unnecessary_review' if row['output']['decision'] == 'needs_review' else 'unsupported_decision')
        group = groups.setdefault(w['id'],dict(planned=0, final_correct=0, raw_correct=0,
            accepted_completions=0, correct_review_requests=0, mechanically_complete=0, outcomes=Counter()))
        group['planned'] += 1; group['final_correct'] += int(correct); group['raw_correct'] += int(raw_correct)
        group['accepted_completions'] += int(correct and not review); group['correct_review_requests'] += int(review)
        group['mechanically_complete'] += int(mechanical); group['outcomes'][disposition] += 1
        if live and mechanical:
            beneficial += int(correct and not raw_correct); harmful += int(raw_correct and not correct)
            recoveries += int(row['evidence_check']['status'] == 'supported_source_recovery')
        details.append({'case_id':case['id'], 'workload_id':w['id'], 'reference':case['reference'],
            'output':row.get('output') if row else None, 'raw_model_answer':row.get('raw_model_answer') if row else None,
            'check_status':row.get('evidence_check',{}).get('status') if row else None, 'disposition':disposition})
    live_rows = [r for r in report['trials'] if r['workload_id'] == 'model-v6']
    gaps = [(timestamp(b['started_at'])-timestamp(a['finished_at'])).total_seconds() for a,b in zip(live_rows,live_rows[1:])]
    require(all(g >= 31 for g in gaps), 'Completion pacing changed')
    passed = all_complete and report['stop_reason'] is None and report['visited_cases'] == 40 and groups['model-v6']['final_correct'] == 40
    return {'schema_version':'fabric.fresh-clause-evaluation/v2', 'stage':stage, 'unique_cases':40,
            'planned_decisions':80, 'recorded_decisions':len(rows), 'unrun_decisions':80-len(rows),
            'stop_reason':report['stop_reason'], 'candidate_statistics':groups, 'case_diagnostics':details,
            'stage_passed':bool(passed), 'minimum_gap_seconds':min(gaps) if gaps else None,
            'beneficial_decision_changes':beneficial, 'harmful_decision_changes':harmful,
            'deterministic_source_recoveries':recoveries, 'eligible':False, 'authorizes_execution':False,
            'scope':'Owner-adopted model-review references; source-separated public evaluation; pretraining unknown. No consumer, scale, value, learning or production promotion.'}


def audit(local, frozen, probe_local):
    local = Path(local); bundles, record = load(local,frozen,probe_local)
    marker = json.loads((local/'access-started.json').read_text())
    ids = sorted(b['plan']['workloads'][0]['cases'][0]['id'] for b in bundles)
    shared = json.loads((CLAIM_ROOT/(pipeline.digest(ids)+'.json')).read_text())
    require(pipeline.digest(marker) == pipeline.digest(shared) and marker['freeze_sha256'] == file_hash(frozen)
            and marker['case_ids'] == ids and marker['cases_sha256'] == pipeline.digest(ids)
            and marker['stage'] == record['stage'] and marker['cohort_consumed_for_fresh_selection'] is True
            and marker['automatic_retries'] == 0 and marker['planned_model_trials'] == 40
            and marker['schema_version'] == 'fabric.confirmation-access-started/v1', 'Access claim changed')
    require(timestamp(marker['at']) >= timestamp(record['at']), 'Access predates freeze')
    report = json.loads((local/'run'/'report.json').read_text())
    require(report['visited_cases'] == 40 or report['stop_reason'] is not None, 'Stage is still active')
    expected_journals = {local/'run'/('%02d' % (i+1))/'trials.jsonl' for i in range(40)}
    require(set((local/'run').rglob('trials.jsonl')) <= expected_journals,
            'Unreported worker journal outside the planned cohort')
    journals = []
    for index,bundle in enumerate(bundles):
        path = local/'run'/('%02d' % (index+1))
        if (path/'trials.jsonl').exists():
            require(pipeline.digest(json.loads((path/'frozen-bundle.json').read_text())) == pipeline.digest(bundle),
                    'Retained worker bundle changed')
            journals.extend(json.loads(s) for s in (path/'trials.jsonl').read_text().splitlines())
    require(pipeline.digest(journals) == pipeline.digest(report['trials']), 'Worker journals differ from report')
    require(all(timestamp(r['started_at']) >= timestamp(marker['at']) for r in journals), 'Trial predates cohort claim')
    live_rows = [r for r in journals if r['workload_id'] == 'model-v6']
    if live_rows:
        require((timestamp(live_rows[0]['started_at'])-timestamp(record['prerequisite']['last_finished_at'])).total_seconds() >= 31,
                'Cross-stage completion pacing changed')
    return summarize(report,bundles,record['stage']), report, marker


def write_audit(local, frozen, probe_local, output):
    summary, report, marker = audit(local,frozen,probe_local)
    output = Path(output); output.mkdir(mode=0o700,parents=True,exist_ok=False)
    exclusive(output/'summary.json',encoded(summary)); exclusive(output/'access-started.json',encoded(marker))
    exclusive(output/'trials.jsonl',''.join(json.dumps(r,sort_keys=True)+'\n' for r in report['trials']).encode())
    return summary


def run(local, frozen, probe_local, connection_path):
    local = Path(local); bundles, record = load(local,frozen,probe_local)
    require_committed(frozen,record)
    connection = json.loads(Path(connection_path).read_text())
    profile = {k:connection[k] for k in ('id','api_base','model','system_fingerprint')}
    profile['id'] += '-evidence-128'; profile.update(max_tokens=128,timeout_seconds=30)
    require(pipeline.digest(profile) == record['runtime_profile_sha256'], 'Connection differs from selected profile')
    os.environ['FOLSOM_PROXY_API_BASE'] = profile['api_base']
    os.environ['FOLSOM_PROXY_KEY_FILE'] = connection['api_key_file']
    from proxy_inference import credentials
    credentials(profile)
    ids = {b['plan']['workloads'][0]['cases'][0]['id'] for b in bundles}
    inventory.verify_unused(INVENTORY_ROOT,ids)
    if (local/'run').exists(): raise FileExistsError('Stage cannot resume')
    elapsed = (datetime.now(timezone.utc)-timestamp(record['prerequisite']['last_finished_at'])).total_seconds()
    require(elapsed >= 0, 'Future prerequisite completion')
    if elapsed < 31: time.sleep(31-elapsed)
    claim(local,frozen,bundles,record)
    os.environ['FOLSOM_PROXY_INFERENCE_ENABLED'] = '1'
    return execute(bundles,local/'run',progress=True,
        validator=lambda b:validate_bundles(record['stage'],b), decision_validator=mechanical_result,
        reference_scope='Owner-adopted v2 source-separated public references; one consumed cohort; training exposure unknown')
