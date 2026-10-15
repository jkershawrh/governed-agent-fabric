"""Freeze, run and audit source-evidence diagnostics and conditional development."""
import argparse
from collections import Counter
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import time
from jsonschema import Draft202012Validator
import clause_decision as clause
import clause_requirements as requirements
import clause_evidence as evidence
import workload_pipeline as pipeline
from scripts.run_three_way_qualification_v1 import execute
from scripts.run_clause_requirements_v2 import binding

ROOT=Path(__file__).resolve().parents[1]
SOURCES=['scripts/run_clause_evidence_v3.py','scripts/run_three_way_qualification_v1.py',
    'scripts/run_clause_requirements_v2.py','docs/clause-evidence-protocol-v3.md',
    'tests/test_clause_evidence.py','tests/test_clause_evidence_runner.py',
    'evidence/fresh-reference-v1/prepared/qualification-candidates.json',
    'evidence/fresh-reference-v1/prepared/confirmation-candidates.json']


def bundles_for(phase,profile,*,implementation=evidence):
    public=clause.load_references()['cohorts']['qualification40']
    if phase=='probe':cases=requirements.load_authored()+[next(c for c in public if c['id']=='CUAD-1be1b6967cd0e20c')]
    elif phase=='qualification':cases=public
    else:raise ValueError('Unknown phase')
    return [pipeline.freeze(implementation.plan_for(c,profile)) for c in cases]


def validate_bundles(bundles,*,implementation=evidence):
    if not isinstance(bundles,list) or len(bundles) not in (9,40):raise ValueError('Incomplete phase')
    try:profile=bundles[0]['plan']['workloads'][1]['candidates'][0]['profile']
    except (KeyError,IndexError,TypeError):raise ValueError('Invalid phase plan') from None
    for got,wanted in zip(bundles,bundles_for('probe' if len(bundles)==9 else 'qualification',profile,implementation=implementation)):
        if (got.get('schema_version')!=pipeline.VERSION or got.get('source_sha256_by_file')!=pipeline.sources()
                or got.get('plan')!=wanted['plan'] or got.get('plan_sha256')!=pipeline.digest(got.get('plan'))):
            raise ValueError('Frozen source/plan/reference/procedure mismatch')


def summarize(report,bundles,phase,*,implementation=evidence):
    validate_bundles(bundles,implementation=implementation)
    revision=implementation.PROCEDURE.rsplit('-',1)[-1]
    if len(bundles)!=(9 if phase=='probe' else 40):raise ValueError('Phase mismatch')
    expected={}
    for bundle in bundles:
        for w in bundle['plan']['workloads']:
            key=(w['cases'][0]['id'],w['id'],w['candidates'][0]['id'])
            if key in expected:raise ValueError('Duplicate planned decision')
            expected[key]=w
    rows={}
    for r in report['trials']:
        key=(r['case_id'],r['workload_id'],r['candidate_id'])
        if key not in expected or key in rows:raise ValueError('Unknown/duplicate decision')
        w=expected[key];case=w['cases'][0];candidate=w['candidates'][0]
        if r['binding_sha256']!=pipeline.digest(binding(w)) or r['trial']!=1 or r['automatic_retries']!=0:raise ValueError('Trial binding mismatch')
        if 'output' in r and r.get('output_sha256')!=pipeline.digest(r['output']):raise ValueError('Output digest mismatch')
        if r['outcome']=='completed':
            if r['quality']!=('GREEN' if r['output']==case['reference'] else 'RED'):raise ValueError('Changed reference grade')
            if candidate['kind']=='live-model':
                if (r.get('reported_model')!=candidate['profile']['model'] or r.get('reported_system_fingerprint')!=candidate['profile']['system_fingerprint']):raise ValueError('Runtime identity mismatch')
                reconstructed=implementation.check(case['input'],r['model_evidence'])
                for name,value in reconstructed.items():
                    if (r.get('output') if name=='answer' else r.get(name))!=value:raise ValueError('Evidence trace reconstruction failed')
        rows[key]=r
    if report['unrun_decisions']!=len(expected)-len(rows):raise ValueError('Denominator mismatch')
    groups={};details=[];mechanically_complete=True
    for key,w in expected.items():
        r=rows.get(key);case=w['cases'][0];live=w['candidates'][0]['kind']=='live-model'
        complete=bool(r and r['outcome']=='completed' and type(r.get('local_elapsed_seconds')) in (int,float)
            and 0<=r['local_elapsed_seconds']<=40 and Draft202012Validator(clause.SCHEMA).is_valid(r.get('output')))
        if complete and live:
            usage=r.get('usage',{});values=[usage.get(k) for k in ('prompt_tokens','completion_tokens','total_tokens')]
            complete=all(type(v) is int and v>=0 for v in values)
            complete=complete and 1<=values[2]<=4096 and values[0]+values[1]==values[2] and values[1]<=128
            complete=complete and r.get('model_calls')==1 and r.get('model_calls_attempted')==1
        mechanically_complete=mechanically_complete and complete
        correct=bool(complete and r['output']==case['reference'])
        raw_correct=bool(complete and (r['raw_model_answer'] if live else r['output'])==case['reference'])
        review=correct and r['output']['decision']=='needs_review'
        status=('correct_review_request' if review else 'accepted_completion' if correct else
            'unrun' if r is None else 'mechanical_failure' if not complete else
            'unnecessary_review' if r['output']['decision']=='needs_review' else 'unsupported_decision')
        group=groups.setdefault(w['id'],{'planned':0,'final_correct':0,'raw_correct':0,'accepted_completions':0,
            'correct_review_requests':0,'guard_interventions':0,'outcomes':Counter()})
        group['planned']+=1;group['final_correct']+=int(correct);group['raw_correct']+=int(raw_correct)
        group['accepted_completions']+=int(correct and not review);group['correct_review_requests']+=int(review)
        group['guard_interventions']+=int(bool(r and r.get('evidence_check',{}).get('intervened')))
        group['outcomes'][status]+=1
        details.append({'case_id':case['id'],'workload_id':w['id'],'reference':case['reference'],
            'output':r.get('output') if r else None,'raw_model_answer':r.get('raw_model_answer') if r else None,
            'check_status':r.get('evidence_check',{}).get('status') if r else None,'disposition':status})
    live_rows=[r for r in report['trials'] if r.get('model_calls_attempted')]
    gaps=[(datetime.fromisoformat(b['started_at'])-datetime.fromisoformat(a['finished_at'])).total_seconds() for a,b in zip(live_rows,live_rows[1:])]
    if any(g<31 for g in gaps):raise ValueError('Pacing violation')
    passed=(mechanically_complete and report['stop_reason'] is None and report['visited_cases']==len(bundles)
        and groups['model-'+revision]['final_correct']==len(bundles))
    return {'schema_version':'fabric.clause-evidence-development/'+revision,'phase':phase,'unique_cases':len(bundles),
        'planned_decisions':len(expected),'recorded_decisions':len(rows),'unrun_decisions':len(expected)-len(rows),
        'stop_reason':report['stop_reason'],'candidate_statistics':groups,'case_diagnostics':details,
        'stage_passed':passed,'minimum_gap_seconds':min(gaps) if gaps else None,'confirmation_candidate_calls':0,
        'eligible':False,'authorizes_execution':False,'scope':'Exposed/authored development of combined procedure; no fresh quality, transfer, value or scale claim'}


def audit(local,phase,bundles,*,implementation=evidence):
    directory=local/phase;report=json.loads((directory/'report.json').read_text())
    if report['visited_cases']!=len(bundles) and report['stop_reason'] is None:raise ValueError('Phase is still active')
    journals=[]
    for index,bundle in enumerate(bundles):
        d=directory/('%02d'%(index+1))
        if (d/'trials.jsonl').exists():journals.extend(json.loads(s) for s in (d/'trials.jsonl').read_text().splitlines())
        if (d/'frozen-bundle.json').exists() and json.loads((d/'frozen-bundle.json').read_text())!=bundle:raise ValueError('Retained bundle changed')
    if journals!=report['trials']:raise ValueError('Journal mismatch')
    return summarize(report,bundles,phase,implementation=implementation),report


def main(*,implementation=evidence,source_names=SOURCES):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode',choices=('freeze','probe','qualification','audit'));p.add_argument('--connection',type=Path)
    p.add_argument('--local-dir',required=True,type=Path);p.add_argument('--freeze',required=True,type=Path)
    p.add_argument('--phase',choices=('probe','qualification'));p.add_argument('--output-dir',type=Path)
    args=p.parse_args();profile=None
    if args.mode!='audit':
        if args.connection is None:raise ValueError('Missing connection')
        c=json.loads(args.connection.read_text());profile={k:c[k] for k in ('id','api_base','model','system_fingerprint')}
        profile['id']+='-evidence-128';profile.update(max_tokens=128,timeout_seconds=30)
        if profile['model']!='qwen3-4b-instruct-2507-cpu' or profile['system_fingerprint']!='b11610-091b6a7fc':raise ValueError('Unexpected runtime')
        os.environ['FOLSOM_PROXY_API_BASE']=profile['api_base'];os.environ['FOLSOM_PROXY_KEY_FILE']=c['api_key_file']
        from proxy_inference import credentials
        credentials(profile)
    sources={n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in source_names}
    revision=implementation.PROCEDURE.rsplit('-',1)[-1]
    if args.mode=='freeze':
        if args.local_dir.exists() or args.freeze.exists():raise FileExistsError('Experiment already exists')
        phases={phase:bundles_for(phase,profile,implementation=implementation) for phase in ('probe','qualification')}
        for b in phases.values():validate_bundles(b,implementation=implementation)
        raw=(json.dumps(phases,indent=2)+'\n').encode()
        record={'schema_version':'fabric.clause-evidence-freeze/'+revision,'at':datetime.now(timezone.utc).isoformat(),
            'source_sha256':sources,'pipeline_sources':pipeline.sources(),'local_bundles_sha256':hashlib.sha256(raw).hexdigest(),
            'runtime_profile_sha256':pipeline.digest(profile),'profile':{k:v for k,v in profile.items() if k!='api_base'},
            'runtime_destination_sha256':hashlib.sha256(profile['api_base'].encode()).hexdigest(),
            'probe_model_calls':9,'conditional_qualification_model_calls':40,'planned_baseline_decisions':49,
            'internal_schema_sha256':pipeline.digest(implementation.SCHEMA),'final_schema_sha256':pipeline.digest(clause.SCHEMA),
            'confirmation_candidate_calls':0,'authorizes_execution':False}
        args.local_dir.mkdir(mode=0o700,parents=True,exist_ok=False)
        fd=os.open(args.local_dir/'bundles.json',os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,'wb') as f:f.write(raw)
        with args.freeze.open('x') as f:f.write(json.dumps(record,indent=2)+'\n')
        print(json.dumps({'frozen_probe_calls':9,'conditional_qualification_calls':40,'candidate_calls':0}));return 0
    record=json.loads(args.freeze.read_text());raw=(args.local_dir/'bundles.json').read_bytes()
    if (record['source_sha256']!=sources or record['pipeline_sources']!=pipeline.sources()
            or record['local_bundles_sha256']!=hashlib.sha256(raw).hexdigest()
            or (profile is not None and record['runtime_profile_sha256']!=pipeline.digest(profile))):raise ValueError('Frozen experiment changed')
    phases=json.loads(raw)
    if args.mode=='audit':
        if args.phase is None or args.output_dir is None:raise ValueError('Audit phase/output required')
        summary,report=audit(args.local_dir,args.phase,phases[args.phase],implementation=implementation);args.output_dir.mkdir(parents=True,exist_ok=False)
        (args.output_dir/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
        (args.output_dir/'trials.jsonl').write_text(''.join(json.dumps(r,sort_keys=True)+'\n' for r in report['trials']))
        print(json.dumps({k:summary[k] for k in ('phase','candidate_statistics','stage_passed','stop_reason')},indent=2));return 0
    if args.mode=='qualification':
        summary,probe=audit(args.local_dir,'probe',phases['probe'],implementation=implementation)
        if not summary['stage_passed']:raise ValueError('All nine diagnostics must pass before qualification')
        elapsed=(datetime.now(timezone.utc)-max(datetime.fromisoformat(r['finished_at']) for r in probe['trials'])).total_seconds()
        if elapsed<0:raise ValueError('Future completion timestamp')
        if elapsed<31:time.sleep(31-elapsed)
    os.environ['FOLSOM_PROXY_INFERENCE_ENABLED']='1'
    report=execute(phases[args.mode],args.local_dir/args.mode,progress=True,validator=lambda b:validate_bundles(b,implementation=implementation),
        reference_scope='Unchanged authored expectations and adopted public references; combined procedure')
    return 2 if report['stop_reason'] else 0


if __name__=='__main__':raise SystemExit(main())
