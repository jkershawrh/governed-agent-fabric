"""Frozen, serial three-way qualification development; confirmation stays unused."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import time
import clause_decision as clause
import workload_pipeline as pipeline
from reference_audit import case_ids

ROOT=Path(__file__).resolve().parents[1]
INTERVAL=31


def bundles_for(cases,profile):
    case_ids(cases)
    if len(cases)>40:raise ValueError('At most forty qualification cases')
    bundles=[]
    for case in cases:
        plan=clause.plan_for(case,{'id':'lexical-v1'},live=False)
        plan['id']='three-way-qualification-'+case['id']
        plan['workloads'].extend(clause.plan_for(case,profile,live=True)['workloads'])
        bundles.append(pipeline.freeze(plan))
    return bundles


def validate_bundles(bundles):
    if not isinstance(bundles,list) or not 1<=len(bundles)<=40:raise ValueError('Invalid case count')
    cases=[];profile=None
    for bundle in bundles:
        if (bundle.get('schema_version')!=pipeline.VERSION
                or bundle.get('source_sha256_by_file')!=pipeline.sources()
                or bundle.get('plan_sha256')!=pipeline.digest(bundle.get('plan'))):
            raise ValueError('Frozen source or plan changed')
        try:
            workloads=bundle['plan']['workloads'];case=workloads[0]['cases'][0]
            current=workloads[1]['candidates'][0]['profile']
            expected=bundles_for([case],current)[0]['plan']
        except (KeyError,IndexError,TypeError):
            raise ValueError('Invalid qualification plan') from None
        if bundle['plan']!=expected or (profile is not None and profile!=current):
            raise ValueError('Qualification comparison changed')
        profile=current;cases.append(case)
    case_ids(cases)


def execute(bundles,output,*,progress=False,validator=validate_bundles,
            reference_scope='owner-adopted independent model review',decision_validator=None):
    validator(bundles)
    output=Path(output);output.mkdir(mode=0o700,parents=True,exist_ok=False)
    report={'schema_version':'fabric.three-way-qualification-run/v1',
        'started_at':datetime.now(timezone.utc).isoformat(),'planned_cases':len(bundles),
        'planned_decisions':2*len(bundles),'trials':[],'cells':[],'visited_cases':0,
        'stop_reason':None,'minimum_seconds_after_completion':INTERVAL,'automatic_retries':0,
        'authorizes_execution':False,'reference_scope':reference_scope}
    last_finished=None
    for index,bundle in enumerate(bundles):
        now=time.monotonic()
        if last_finished is not None and INTERVAL>now-last_finished:
            time.sleep(INTERVAL-(now-last_finished))
        directory=output/('%02d'%(index+1))
        with (output/'intents.jsonl').open('a') as stream:
            stream.write(json.dumps({'case_id':bundle['plan']['workloads'][0]['cases'][0]['id'],
                'plan_sha256':bundle['plan_sha256'],'at':datetime.now(timezone.utc).isoformat()})+'\n')
        report['visited_cases']+=1
        try:
            result=pipeline.run(bundle,directory)
            report['trials'].extend(result['trials']);report['cells'].extend(result['cells'])
            if decision_validator is not None and not decision_validator(result):
                report['stop_reason']='mechanical-boundary-failure'
            if any(t['outcome']!='completed' for t in result['trials']):
                report['stop_reason']='mechanical-failure'
            for row in result['trials']:
                if row.get('model_calls_attempted'):
                    total=row.get('usage',{}).get('total_tokens')
                    if type(total) is not int or not 1<=total<=4096:
                        report['stop_reason']='context-budget-unverified-or-exceeded'
        except BaseException as error:
            partial=directory/'trials.jsonl'
            if partial.is_file():
                report['trials'].extend(json.loads(line) for line in partial.read_text().splitlines())
            report['stop_reason']=type(error).__name__
        last_finished=time.monotonic()
        report['unrun_cases']=len(bundles)-report['visited_cases']
        report['unrun_decisions']=report['planned_decisions']-len(report['trials'])
        report['last_updated_at']=datetime.now(timezone.utc).isoformat()
        (output/'report.json').write_text(json.dumps(report,indent=2)+'\n')
        if progress:
            print(json.dumps({'visited_cases':report['visited_cases'],'planned_cases':len(bundles),
                'last_outcomes':[r['outcome'] for r in report['trials'][-2:]],'stop_reason':report['stop_reason']}),flush=True)
        if report['stop_reason']:break
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=('freeze','run'))
    parser.add_argument('--connection',required=True,type=Path)
    parser.add_argument('--local-dir',required=True,type=Path)
    parser.add_argument('--freeze',required=True,type=Path)
    args=parser.parse_args()
    connection=json.loads(args.connection.read_text())
    profile={k:connection[k] for k in ('id','api_base','model','system_fingerprint')}
    profile.update(max_tokens=64,timeout_seconds=30)
    if (profile['model']!='qwen3-4b-instruct-2507-cpu'
            or profile['system_fingerprint']!='b11610-091b6a7fc'):
        raise ValueError('Unapproved qualification runtime')
    os.environ['FOLSOM_PROXY_API_BASE']=profile['api_base']
    os.environ['FOLSOM_PROXY_KEY_FILE']=connection['api_key_file']
    from proxy_inference import credentials
    credentials(profile)
    source_names=['scripts/run_three_way_qualification_v1.py','scripts/adopt_clause_review_v1.py','scripts/summarize_three_way_v1.py',
        'docs/three-way-qualification-protocol-v1.md','evidence/three-way-reference-v1/adoption.json',
        'evidence/fresh-reference-v1/prepared/qualification-candidates.json',
        'evidence/fresh-reference-v1/prepared/confirmation-candidates.json']
    source_hashes={n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in source_names}
    if args.mode=='freeze':
        if args.local_dir.exists() or args.freeze.exists():raise FileExistsError('Freeze already exists')
        references=clause.load_references();cases=references['cohorts']['qualification40']
        confirmation=references['cohorts']['confirmation40']
        if len(cases)!=40 or set(case_ids(cases))&set(case_ids(confirmation)):
            raise ValueError('Qualification/confirmation separation failed')
        bundles=bundles_for(cases,profile);validate_bundles(bundles)
        raw=(json.dumps(bundles,indent=2)+'\n').encode()
        freeze={'schema_version':'fabric.three-way-qualification-freeze/v1',
            'at':datetime.now(timezone.utc).isoformat(),'source_sha256':source_hashes,
            'pipeline_sources':pipeline.sources(),'local_bundles_sha256':hashlib.sha256(raw).hexdigest(),
            'runtime_profile_sha256':pipeline.digest(profile),
            'profile':{k:v for k,v in profile.items() if k!='api_base'},
            'runtime_destination_sha256':hashlib.sha256(profile['api_base'].encode()).hexdigest(),
            'cases_sha256':pipeline.digest(cases),'planned_case_ids':case_ids(cases),
            'planned_model_calls':40,'planned_baseline_decisions':40,'confirmation_candidate_calls':0,
            'minimum_seconds_after_completion':INTERVAL,'authorizes_execution':False}
        args.local_dir.mkdir(mode=0o700,parents=True,exist_ok=False)
        fd=os.open(args.local_dir/'bundles.json',os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,'wb') as stream:stream.write(raw)
        with args.freeze.open('x') as stream:stream.write(json.dumps(freeze,indent=2)+'\n')
        print(json.dumps({'frozen_cases':40,'planned_decisions':80,'candidate_calls':0}))
        return 0
    freeze=json.loads(args.freeze.read_text());raw=(args.local_dir/'bundles.json').read_bytes()
    if (freeze['source_sha256']!=source_hashes or freeze['pipeline_sources']!=pipeline.sources()
            or freeze['local_bundles_sha256']!=hashlib.sha256(raw).hexdigest()
            or freeze['runtime_profile_sha256']!=pipeline.digest(profile)):
        raise ValueError('Frozen experiment changed')
    os.environ['FOLSOM_PROXY_INFERENCE_ENABLED']='1'
    result=execute(json.loads(raw),args.local_dir/'run',progress=True)
    return 2 if result['stop_reason'] else 0


if __name__=='__main__':raise SystemExit(main())
