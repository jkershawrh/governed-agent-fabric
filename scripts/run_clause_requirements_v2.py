"""Frozen paired diagnostics, then gated qualification for requirements v2."""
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
import clause_requirements as req
import workload_pipeline as pipeline
from scripts.run_three_way_qualification_v1 import execute as paced_execute

ROOT=Path(__file__).resolve().parents[1]
SOURCES=['scripts/run_clause_requirements_v2.py','scripts/run_three_way_qualification_v1.py',
    'docs/clause-requirements-protocol-v2.md','evidence/clause-requirements-v2/v1-prompt-digests.json',
    'evidence/fresh-reference-v1/prepared/qualification-candidates.json',
    'evidence/fresh-reference-v1/prepared/confirmation-candidates.json']


def bundles_for(phase,profile):
    if phase=='probe':
        known=next(case for case in clause.load_references()['cohorts']['qualification40']
                   if case['id']=='CUAD-1be1b6967cd0e20c')
        return [pipeline.freeze(req.plan_for(case,profile,procedure=procedure))
            for case in req.load_authored()+[known] for procedure in (clause.PROCEDURE,req.PROCEDURE)]
    if phase=='qualification':
        return [pipeline.freeze(req.plan_for(case,profile))
            for case in clause.load_references()['cohorts']['qualification40']]
    raise ValueError('Unknown development phase')


def validate_bundles(bundles):
    if not isinstance(bundles,list) or len(bundles) not in (18,40):
        raise ValueError('Incomplete development phase')
    try:profile=bundles[0]['plan']['workloads'][1]['candidates'][0]['profile']
    except (KeyError,IndexError,TypeError):raise ValueError('Invalid phase plan') from None
    expected=bundles_for('probe' if len(bundles)==18 else 'qualification',profile)
    for bundle,wanted in zip(bundles,expected):
        if (bundle.get('schema_version')!=pipeline.VERSION
                or bundle.get('source_sha256_by_file')!=pipeline.sources()
                or bundle.get('plan')!=wanted['plan']
                or bundle.get('plan_sha256')!=pipeline.digest(bundle.get('plan'))):
            raise ValueError('Frozen phase/source/procedure/reference binding changed')


def binding(w):
    return {'workload_id':w['id'],'procedure_revision':w['procedure_revision'],
        'candidate_profile_sha256':pipeline.digest(w['candidates'][0]['profile']),
        'cases_sha256':pipeline.digest(w['cases']),'schema_sha256':pipeline.digest(w['output_schema']),
        'budgets':w['budgets'],'split':'development'}


def audit_rows(report,bundles):
    validate_bundles(bundles)
    expected={}
    for bundle in bundles:
        for w in bundle['plan']['workloads']:
            key=(w['cases'][0]['id'],w['id'],w['candidates'][0]['id'])
            if key in expected:raise ValueError('Duplicate planned trial')
            expected[key]=w
    rows={}
    for row in report['trials']:
        key=(row['case_id'],row['workload_id'],row['candidate_id'])
        if key not in expected or key in rows:raise ValueError('Unknown or duplicate trial')
        w=expected[key]
        if (row['binding_sha256']!=pipeline.digest(binding(w)) or row['trial']!=1
                or row['automatic_retries']!=0):raise ValueError('Trial binding changed')
        if 'output' in row and row.get('output_sha256')!=pipeline.digest(row['output']):
            raise ValueError('Output binding changed')
        rows[key]=row
    return expected,rows


def mechanically_complete(row,w):
    if (not row or row['outcome']!='completed'
            or type(row.get('local_elapsed_seconds')) not in (int,float)
            or not 0<=row['local_elapsed_seconds']<=40
            or not Draft202012Validator(clause.SCHEMA).is_valid(row.get('output'))):return False
    if w['candidates'][0]['kind']=='live-model':
        total=row.get('usage',{}).get('total_tokens')
        if type(total) is not int or not 1<=total<=4096:return False
    return True


def diagnostics_passed(report,bundles):
    try:
        expected,rows=audit_rows(report,bundles)
        if (len(bundles)!=18 or report['stop_reason'] is not None or report['visited_cases']!=18
                or report['unrun_decisions']!=0 or len(rows)!=36):return False
        if any(not mechanically_complete(rows.get(key),w) for key,w in expected.items()):return False
        revised=[(rows[key],w) for key,w in expected.items() if w['id']=='model-v2']
        return len(revised)==9 and all(row['output']==w['cases'][0]['reference'] for row,w in revised)
    except (KeyError,TypeError,ValueError):return False


def source_hashes():
    return {name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in SOURCES}


def audit_phase(local,phase,bundles):
    directory=local/phase
    report=json.loads((directory/'report.json').read_text())
    if report['visited_cases']!=len(bundles) and report['stop_reason'] is None:
        raise ValueError('Phase still active')
    expected,rows=audit_rows(report,bundles)
    journals=[]
    for index,bundle in enumerate(bundles):
        path=directory/('%02d'%(index+1))
        if (path/'trials.jsonl').is_file():
            journals.extend(json.loads(s) for s in (path/'trials.jsonl').read_text().splitlines())
        if (path/'frozen-bundle.json').is_file():
            if json.loads((path/'frozen-bundle.json').read_text())!=bundle:raise ValueError('Retained plan changed')
    if journals!=report['trials']:raise ValueError('Journal/aggregate mismatch')
    diagnostics=[];groups={}
    for key,w in expected.items():
        case=w['cases'][0];candidate=w['candidates'][0];row=rows.get(key)
        complete=mechanically_complete(row,w)
        correct=complete and row['output']==case['reference']
        review=correct and row['output']['decision']=='needs_review'
        status=('correct_review_request' if review else 'accepted_completion' if correct else
                'unrun' if row is None else 'mechanical_failure' if not complete else
                'unnecessary_review' if row['output']['decision']=='needs_review' else 'unsupported_decision')
        if row and row['outcome']=='completed' and candidate['kind']=='live-model':
            if (row.get('reported_model')!=candidate['profile']['model']
                    or row.get('reported_system_fingerprint')!=candidate['profile']['system_fingerprint']):
                raise ValueError('Runtime identity mismatch')
        if row and row['outcome']=='completed':
            if row['quality']!=('GREEN' if row['output']==case['reference'] else 'RED'):
                raise ValueError('Stored grade differs from frozen reference')
        group_id=w['id']+'/'+candidate['id']
        group=groups.setdefault(group_id,{'planned':0,'decision_correct':0,'accepted_completions':0,
            'correct_review_requests':0,'outcomes':Counter()})
        group['planned']+=1;group['decision_correct']+=int(correct)
        group['accepted_completions']+=int(correct and not review);group['correct_review_requests']+=int(review)
        group['outcomes'][status]+=1
        diagnostics.append({'case_id':case['id'],'workload_id':w['id'],'candidate_id':candidate['id'],
            'reference':case['reference'],'output':row.get('output') if row else None,'disposition':status})
    for group in groups.values():
        group['decision_quality_passed']=group['decision_correct']==group['planned'] and report['stop_reason'] is None
    live=[r for r in report['trials'] if r.get('model_calls_attempted')]
    gaps=[(datetime.fromisoformat(b['started_at'])-datetime.fromisoformat(a['finished_at'])).total_seconds()
        for a,b in zip(live,live[1:])]
    if any(g<31 for g in gaps):raise ValueError('Pacing boundary violated')
    if report['unrun_decisions']!=2*len(bundles)-len(rows):raise ValueError('Unrun denominator mismatch')
    return {'schema_version':'fabric.clause-requirements-development/v2','phase':phase,
        'unique_cases':9 if phase=='probe' else 40,
        'authored_cases':8 if phase=='probe' else 0,'known_exposed_counterexamples':1 if phase=='probe' else 0,'planned_case_procedure_slots':len(bundles),
        'planned_decisions':2*len(bundles),'recorded_decisions':len(rows),'unrun_decisions':report['unrun_decisions'],
        'stop_reason':report['stop_reason'],'candidate_statistics':groups,'case_diagnostics':diagnostics,
        'diagnostic_stage_passed':diagnostics_passed(report,bundles) if phase=='probe' else None,
        'minimum_gap_seconds':min(gaps) if gaps else None,'confirmation_candidate_calls':0,
        'eligible':False,'authorizes_execution':False,
        'scope':'Eight authored diagnostics and one known exposed counterexample; no fresh qualification claim' if phase=='probe' else 'Exposed qualification development; no confirmation or transfer claim'},report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=('freeze','probe','qualification','audit'))
    parser.add_argument('--connection',type=Path)
    parser.add_argument('--local-dir',required=True,type=Path)
    parser.add_argument('--freeze',required=True,type=Path)
    parser.add_argument('--phase',choices=('probe','qualification'))
    parser.add_argument('--output-dir',type=Path)
    args=parser.parse_args()
    profile=None
    if args.mode!='audit':
        if args.connection is None:raise ValueError('Connection file required')
        connection=json.loads(args.connection.read_text())
        profile={k:connection[k] for k in ('id','api_base','model','system_fingerprint')}
        profile.update(max_tokens=64,timeout_seconds=30)
        if profile['model']!='qwen3-4b-instruct-2507-cpu' or profile['system_fingerprint']!='b11610-091b6a7fc':
            raise ValueError('Unexpected runtime')
        os.environ['FOLSOM_PROXY_API_BASE']=profile['api_base'];os.environ['FOLSOM_PROXY_KEY_FILE']=connection['api_key_file']
        from proxy_inference import credentials
        credentials(profile)
    if args.mode=='freeze':
        if args.local_dir.exists() or args.freeze.exists():raise FileExistsError('Experiment already frozen')
        phases={phase:bundles_for(phase,profile) for phase in ('probe','qualification')}
        for bundles in phases.values():validate_bundles(bundles)
        raw=(json.dumps(phases,indent=2)+'\n').encode()
        record={'schema_version':'fabric.clause-requirements-freeze/v2','at':datetime.now(timezone.utc).isoformat(),
            'source_sha256':source_hashes(),'pipeline_sources':pipeline.sources(),
            'local_bundles_sha256':hashlib.sha256(raw).hexdigest(),'runtime_profile_sha256':pipeline.digest(profile),
            'profile':{k:v for k,v in profile.items() if k!='api_base'},
            'runtime_destination_sha256':hashlib.sha256(profile['api_base'].encode()).hexdigest(),
            'probe_model_calls':18,'conditional_qualification_model_calls':40,'baseline_decisions':58,
            'confirmation_candidate_calls':0,'authorizes_execution':False}
        args.local_dir.mkdir(parents=True,mode=0o700,exist_ok=False)
        fd=os.open(args.local_dir/'bundles.json',os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,'wb') as f:f.write(raw)
        with args.freeze.open('x') as f:f.write(json.dumps(record,indent=2)+'\n')
        print(json.dumps({'frozen_probe_calls':18,'conditional_qualification_calls':40,'candidate_calls':0}));return 0
    record=json.loads(args.freeze.read_text());raw=(args.local_dir/'bundles.json').read_bytes()
    if (record['source_sha256']!=source_hashes() or record['pipeline_sources']!=pipeline.sources()
            or record['local_bundles_sha256']!=hashlib.sha256(raw).hexdigest()
            or (profile is not None and record['runtime_profile_sha256']!=pipeline.digest(profile))):
        raise ValueError('Frozen source/plan/profile changed')
    phases=json.loads(raw)
    if args.mode=='audit':
        if args.phase is None or args.output_dir is None:raise ValueError('Audit phase and new output directory required')
        summary,report=audit_phase(args.local_dir,args.phase,phases[args.phase])
        args.output_dir.mkdir(parents=True,exist_ok=False)
        (args.output_dir/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
        (args.output_dir/'trials.jsonl').write_text(''.join(json.dumps(t,sort_keys=True)+'\n' for t in report['trials']))
        print(json.dumps({k:summary[k] for k in ('phase','candidate_statistics','diagnostic_stage_passed','stop_reason')},indent=2));return 0
    if args.mode=='qualification':
        summary,probe=audit_phase(args.local_dir,'probe',phases['probe'])
        if summary['diagnostic_stage_passed'] is not True:raise ValueError('V2 must pass all eight authored diagnostics and the known failure first')
        last=max(datetime.fromisoformat(t['finished_at']) for t in probe['trials'])
        elapsed=(datetime.now(timezone.utc)-last).total_seconds()
        if elapsed<0:raise ValueError('Completion timestamp is in the future')
        if elapsed<31:time.sleep(31-elapsed)
    os.environ['FOLSOM_PROXY_INFERENCE_ENABLED']='1'
    report=paced_execute(phases[args.mode],args.local_dir/args.mode,progress=True,
        validator=validate_bundles,reference_scope='Authored expectations and one adopted exposed reference' if args.mode=='probe' else 'Owner-adopted independent model review')
    return 2 if report['stop_reason'] else 0


if __name__=='__main__':raise SystemExit(main())
