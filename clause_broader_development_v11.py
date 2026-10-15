"""Broader exposed development after the complete observed paired comparison."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import time
import clause_observed_comparison_v10 as observed
import clause_requirements as requirements
from clause_observed_comparison_v10 import candidate, observer, require, sha, encoded, exclusive, timestamp, canonical, now

ROOT = Path(__file__).resolve().parent
CLAIM_ROOT = ROOT.parent/'.clause-decision-experiment-claims'
IDENTITY = 'clause-broader-development-v11'
require_ready = observed.require_ready
CASE_DIGEST = 'ce76c83c529df31589dfe9038ce87f2ef6c11fc88a236b655aaff27e9f3a47d0'
INPUTS = {
    'contracts/clause-requirements-diagnostics-v1.json':'9ab4d70347a948d1fca4df983492b1fea4d12e16afabf42637dc890fb7beea92',
    'evidence/three-way-reference-v1/adoption.json':'e5ad7faa5fcf7f4f091763299490b93fd4d664de9176d650cea725f3e0f3cd7f',
    'evidence/clause-evidence-v7/consumed-qualification-inputs.json':'6f2ab4bac3770265c54b9102c58b7ec06ce52204f2c8e5dacd1e481f73564647',
    'evidence/clause-evidence-v7/replay-results.json':'fddd3604ff8c72326c3a72a6aaeadecf56e326747a48aef8eaa5b3e8cae1a8a2',
    'evidence/clause-evidence-v7/replay-summary.json':'1663c0a8b2f66f5f5f5cc387babcf373bf44611abddf22080a988cd80e6b7df4'}
PREREQUISITES = {
    'evidence/clause-observed-comparison-v10/pre-run-freeze.json':'f07f852825fca304e59066d4206a263b61bd5903f8b02135284beadb0687b8bc',
    'evidence/clause-observed-comparison-v10/results/summary.json':'8f2ed22b6dffa0e3515fd7e0d4e1252140b4128295a2ffc3c52dbe7b9da5a4c8',
    'evidence/clause-observed-comparison-v10/results/trials.jsonl':'7b76d47272aa15424313453a405af9d066fb4d8b08e12880bce5c58b1b51b17c',
    'evidence/clause-observed-comparison-v10/results/experiment-started.json':'3e2378ea208354b75c53c0695c7f8fd92cc3f711a105b73a2d915325c175dd3d',
    'evidence/clause-observed-comparison-v10/results/integrity-check.json':'cf92a8185ef32b185331ccfdd1435872e787e24cae9cd5b141313fdbd23d47cc',
    'evidence/clause-observed-comparison-v10/results/ci-before-dispatch.json':'ab7d9d2a053a7ecd0ed40640202e29eae9545bcfd658386110f50e3db5e9e54a'}


def read(name):
    return json.loads((ROOT/name).read_text())


def verify_pins(pins):
    require(all(sha(ROOT/name)==pin for name,pin in pins.items()),'Pinned evidence or input changed')


def cases():
    verify_pins(INPUTS)
    old=candidate.clause.load_references()['cohorts']['qualification40']
    nine=requirements.load_authored()+[next(c for c in old if c['id']=='CUAD-1be1b6967cd0e20c')]
    forty=read('evidence/clause-evidence-v7/consumed-qualification-inputs.json')['cases']
    result=nine+forty
    require(len(nine)==9 and len(forty)==40 and len({c['id'] for c in result})==49
            and len({canonical(c['input']) for c in result})==49
            and candidate.pipeline.digest(result)==CASE_DIGEST,'Broader case coverage or references changed')
    return result


def prior_replay():
    selected={c['id']:c for c in cases()}
    rows=[r for r in read('evidence/clause-evidence-v7/replay-results.json')
          if r['phase'] in ('v6_diagnostics','v6_consumed_qualification')]
    require(len(rows)==49 and {r['case_id'] for r in rows}==set(selected),'Historical replay coverage changed')
    for row in rows:
        case=selected[row['case_id']]
        require(row['input_sha256']==candidate.pipeline.digest(case['input'])
                and row['reference']==case['reference']
                and row['reference_sha256']==candidate.pipeline.digest(case['reference'])
                and row['result']==candidate.checker.check(case['input'],row['result']['model_evidence'])
                and row['correct'] is (row['result']['answer']==case['reference']),'Historical replay cannot be reconstructed')
    require(sum(r['correct'] for r in rows)==48 and [r['case_id'] for r in rows if not r['correct']]
            ==['CUAD-230e6c3cbd2f58c1'],'Historical failed result changed')
    by_id={r['case_id']:r for r in rows}
    return [by_id[c['id']] for c in cases()]


def verify_prerequisite():
    verify_pins(PREREQUISITES)
    frozen=read('evidence/clause-observed-comparison-v10/pre-run-freeze.json')
    verify_pins(frozen['source_sha256'])
    folder='evidence/clause-observed-comparison-v10/results/'
    summary=read(folder+'summary.json');marker=read(folder+'experiment-started.json')
    integrity=read(folder+'integrity-check.json');ci=read(folder+'ci-before-dispatch.json')
    rows=[json.loads(line) for line in (ROOT/(folder+'trials.jsonl')).read_text().splitlines()]
    # The public profile omits the destination. This placeholder is used only
    # for local score reconstruction; the live guard below checks its real digest.
    public_profile=dict(frozen['profile'],api_base='https://example.invalid/v1')
    reconstructed=observed.summarize(candidate.plan_for(public_profile),rows)
    require(canonical(reconstructed)==canonical(summary) and summary['stage_passed'] is True
            and summary['completed_model_calls']==36 and summary['unrun_model_calls']==0,
            'Complete paired prerequisite did not pass')
    require(integrity['audit_processes']==2 and integrity['all_three_artifacts_byte_identical'] is True
            and integrity['frozen_sources_unchanged'] is True and integrity['frozen_source_files']==60
            and integrity['freeze_sha256']==sha(ROOT/'evidence/clause-observed-comparison-v10/pre-run-freeze.json')
            and all(sha(ROOT/folder/name)==pin for name,pin in integrity['artifact_sha256'].items()),
            'Paired audit proof changed')
    require(marker['attempt_consumed'] is True and marker['automatic_retries']==0
            and marker['freeze_sha256']==integrity['freeze_sha256']
            and ci['headSha']==marker['head_sha'] and ci['status']=='completed' and ci['conclusion']=='success'
            and timestamp(frozen['at'])<=timestamp(ci['observed_at'])<=timestamp(marker['at'])
            <=timestamp(rows[0]['started_at']),'Paired claim or CI proof changed')
    return frozen


def require_runtime_profile(profile):
    candidate.validate_profile(profile)
    frozen=read('evidence/clause-observed-comparison-v10/pre-run-freeze.json')
    require(candidate.pipeline.digest(profile)==frozen['profile_sha256'],'Runtime must match the passed paired profile')


def plan_for(profile):
    require_runtime_profile(profile)
    selected=cases()
    return {'profile':profile,'cases':selected,'prior_replay':prior_replay(),
            'slots':[{'case_id':c['id'],'arm':'treatment','group':'diagnostics' if i<9 else 'consumed_qualification',
                      'messages_sha256':candidate.pipeline.digest(candidate.build_messages(c['input'],'treatment'))}
                     for i,c in enumerate(selected)]}


def source_hashes():
    names=['clause_broader_development_v11.py','tests/test_clause_broader_development_v11.py',
           'docs/clause-broader-development-v11.md']+list(INPUTS)+list(PREREQUISITES)
    return {**observed.source_hashes(),**{name:sha(ROOT/name) for name in names}}


def freeze_record(plan,at):
    timestamp(at)
    require(canonical(plan)==canonical(plan_for(plan['profile'])),'Exact broader plan changed')
    profile=plan['profile']
    return {'schema_version':IDENTITY,'at':at,'source_sha256':source_hashes(),
            'plan_sha256':hashlib.sha256(encoded(plan)).hexdigest(),'cases_sha256':CASE_DIGEST,
            'prior_replay_sha256':candidate.pipeline.digest(plan['prior_replay']),
            'profile_sha256':candidate.pipeline.digest(profile),'profile':{k:v for k,v in profile.items() if k!='api_base'},
            'destination_sha256':hashlib.sha256(profile['api_base'].encode()).hexdigest(),
            'planned_cases':49,'planned_model_calls':49,'planned_baseline_decisions':49,
            'completion_gap_seconds':31,'worker_deadline_seconds':40,'automatic_retries':0,'authorizes_execution':False}


def prepare(profile,local,freeze):
    local,freeze=Path(local),Path(freeze)
    if local.exists() or freeze.exists() or (CLAIM_ROOT/(IDENTITY+'.json')).exists():
        raise FileExistsError('Broader stage already prepared or consumed')
    verify_prerequisite();plan=plan_for(profile);record=freeze_record(plan,now())
    local.mkdir(parents=True,mode=0o700);exclusive(local/'plan.json',encoded(plan))
    freeze.parent.mkdir(parents=True,exist_ok=True);exclusive(freeze,encoded(record))
    return record


def load(local,freeze):
    verify_prerequisite();record=json.loads(Path(freeze).read_text())
    raw=(Path(local)/'plan.json').read_bytes();plan=json.loads(raw)
    require(hashlib.sha256(raw).hexdigest()==record.get('plan_sha256'),'Plan bytes changed')
    require(canonical(record)==canonical(freeze_record(plan,record.get('at'))),'Frozen broader contract or source changed')
    return plan


def summarize(plan,rows):
    require(canonical(plan)==canonical(plan_for(plan['profile'])),'Broader scoring plan changed')
    require(isinstance(rows,list) and 0<len(rows)<=49,'Missing or extra rows')
    totals=Counter(planned=49,completed=0,raw_correct=0,final_correct=0,automatic_completions=0,correct_reviews=0,
                   unnecessary_reviews=0,beneficial_checker_changes=0,harmful_checker_changes=0)
    groups={name:Counter(dict(totals,planned=count)) for name,count in [('diagnostics',9),('consumed_qualification',40)]}
    prior={r['case_id']:r for r in plan['prior_replay']};regressions=[];decisions=[];last_finished=None
    for index,row in enumerate(rows):
        case=plan['cases'][index];slot=plan['slots'][index]
        require(isinstance(row,dict) and set(row)=={'case_id','started_at','finished_at','outcome','result','diagnostics'}
                and row['case_id']==case['id'],'Row coverage or order changed')
        started,finished=timestamp(row['started_at']),timestamp(row['finished_at'])
        require(finished>=started and (last_finished is None or (started-last_finished).total_seconds()>=31),'Timing or pacing changed')
        last_finished=finished
        observed.validated_observation(case['input'],plan['profile'],'treatment',
                                       {k:row[k] for k in ('outcome','result','diagnostics')})
        if row['outcome']=='completed':
            require((finished-started).total_seconds()<=40,'Completed worker exceeded deadline')
            result=row['result'];correct=result['answer']==case['reference'];raw_correct=result['raw_model_answer']==case['reference']
            counts={'completed':1,'raw_correct':int(raw_correct),'final_correct':int(correct),
                    'automatic_completions':int(correct and result['answer']['decision']!='needs_review'),
                    'correct_reviews':int(correct and result['answer']['decision']=='needs_review'),
                    'unnecessary_reviews':int(not correct and result['answer']['decision']=='needs_review'),
                    'beneficial_checker_changes':int(correct and not raw_correct),
                    'harmful_checker_changes':int(raw_correct and not correct)}
            totals.update(counts);groups[slot['group']].update(counts)
            if prior[case['id']]['correct'] and not correct:regressions.append(case['id'])
            decisions.append({'case_id':case['id'],'reference':case['reference'],'raw':result['raw_model_answer'],
                              'final':result['answer'],'correct':correct,'prior_v7_final':prior[case['id']]['result']['answer'],
                              'prior_v7_correct':prior[case['id']]['correct']})
        else:require(index==len(rows)-1,'Rows follow a mechanical stop')
    require(len(rows)==49 or rows[-1]['outcome']!='completed','Successful-tail outcomes missing')
    baseline=[{'case_id':c['id'],'answer':candidate.clause.baseline(c['input']),'reference':c['reference'],
               'correct':candidate.clause.baseline(c['input'])==c['reference']} for c in plan['cases']]
    return {'schema_version':IDENTITY+'-summary','planned_cases':49,'planned_model_calls':49,
            'attempted_model_slots':len(rows),'completed_model_calls':totals['completed'],'unrun_model_calls':49-len(rows),
            'automatic_retries':0,**dict(totals),'group_statistics':{k:dict(v) for k,v in groups.items()},
            'prior_replay_correct':48,'prior_replay_planned':49,'prior_correct_regressions':regressions,
            'decisions':decisions,'baseline':baseline,'failure_observation':rows[-1]['diagnostics'],
            'rows_sha256':candidate.pipeline.digest(rows),
            'stage_passed':totals['completed']==49 and totals['final_correct']==49 and totals['harmful_checker_changes']==0 and not regressions,
            'fresh_quality_gate':'AMBER','eligible':False,'authorizes_execution':False,
            'scope':'Exposed broader development; historical replay is not simultaneous control; no fresh quality, scale, value or learning qualification'}


def claim(local,freeze,head):
    if (CLAIM_ROOT/(IDENTITY+'.json')).exists():raise FileExistsError('Broader attempt already consumed')
    load(local,freeze);require(isinstance(head,str) and re.fullmatch('[a-f0-9]{40}',head),'Invalid commit identity')
    marker={'schema_version':IDENTITY+'-started','at':now(),'freeze_sha256':sha(freeze),'head_sha':head,
            'attempt_consumed':True,'automatic_retries':0}
    require(timestamp(marker['at'])>=timestamp(json.loads(Path(freeze).read_text())['at']),'Claim predates freeze')
    CLAIM_ROOT.mkdir(parents=True,exist_ok=True,mode=0o700)
    exclusive(CLAIM_ROOT/(IDENTITY+'.json'),encoded(marker));exclusive(Path(local)/'experiment-started.json',encoded(marker))
    return marker


def run(local,freeze,ci):
    local=Path(local);plan=load(local,freeze);head=require_ready(freeze,ci)
    candidate.proxy.credentials(plan['profile']);claim(local,freeze,head);exclusive(local/'trials.jsonl',b'')
    last_finished=None
    for index,case in enumerate(plan['cases']):
        if last_finished is not None:time.sleep(max(0,31-(time.monotonic()-last_finished)))
        load(local,freeze);row={'case_id':case['id'],'started_at':now()}
        row.update(observed.execute_one(case['input'],plan['profile'],'treatment'));row['finished_at']=now()
        last_finished=time.monotonic()
        if row['outcome']=='completed' and (timestamp(row['finished_at'])-timestamp(row['started_at'])).total_seconds()>40:
            row.update(observer.uncertain('worker_deadline','validation','deadline_exceeded'))
        with (local/'trials.jsonl').open('a') as stream:
            stream.write(json.dumps(row)+'\n');stream.flush();os.fsync(stream.fileno())
        print(json.dumps({'recorded_slots':index+1,'planned_slots':49,'outcome':row['outcome'],'diagnostics':row['diagnostics']}),flush=True)
        if row['outcome']!='completed':break
    result,_,_=audit(local,freeze);exclusive(local/'summary.json',encoded(result));return result


def audit(local,freeze):
    local=Path(local);plan=load(local,freeze);marker=json.loads((local/'experiment-started.json').read_text())
    require(isinstance(marker,dict) and set(marker)=={'schema_version','at','freeze_sha256','head_sha','attempt_consumed','automatic_retries'}
            and marker['schema_version']==IDENTITY+'-started' and marker==json.loads((CLAIM_ROOT/(IDENTITY+'.json')).read_text())
            and marker['freeze_sha256']==sha(freeze) and marker['attempt_consumed'] is True
            and type(marker['automatic_retries']) is int and marker['automatic_retries']==0
            and isinstance(marker['head_sha'],str) and re.fullmatch('[a-f0-9]{40}',marker['head_sha']),'Claim changed')
    require(timestamp(marker['at'])>=timestamp(json.loads(Path(freeze).read_text())['at']),'Claim predates freeze')
    rows=[json.loads(s) for s in (local/'trials.jsonl').read_text().splitlines()]
    require(all(timestamp(r['started_at'])>=timestamp(marker['at']) for r in rows),'Trial predates claim')
    return summarize(plan,rows),rows,marker


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=('freeze','run','audit'));parser.add_argument('--local-dir',type=Path,required=True)
    parser.add_argument('--freeze',type=Path,required=True);parser.add_argument('--connection',type=Path)
    parser.add_argument('--ci',type=Path);parser.add_argument('--output-dir',type=Path);args=parser.parse_args()
    if args.mode=='audit':
        require(args.output_dir is not None,'Audit output directory required');result,rows,marker=audit(args.local_dir,args.freeze)
        args.output_dir.mkdir(parents=True,exist_ok=False)
        exclusive(args.output_dir/'summary.json',encoded(result));exclusive(args.output_dir/'experiment-started.json',encoded(marker))
        exclusive(args.output_dir/'trials.jsonl',''.join(json.dumps(r)+'\n' for r in rows).encode())
        print(json.dumps({'stage_passed':result['stage_passed'],'completed_model_calls':result['completed_model_calls']}));return 0
    require(args.connection is not None,'Private connection required');connection=json.loads(args.connection.read_text())
    profile={k:connection[k] for k in ('id','api_base','model','system_fingerprint')}
    profile['id']+='-evidence-128';profile.update(max_tokens=128,timeout_seconds=30)
    if args.mode=='freeze':
        record=prepare(profile,args.local_dir,args.freeze);print(json.dumps({'planned_model_calls':49,'new_model_calls':0}));return 0
    require(args.ci is not None and profile==load(args.local_dir,args.freeze)['profile'],'CI or matching connection missing')
    os.environ.update(FOLSOM_PROXY_API_BASE=profile['api_base'],FOLSOM_PROXY_KEY_FILE=connection['api_key_file'],FOLSOM_PROXY_INFERENCE_ENABLED='1')
    result=run(args.local_dir,args.freeze,json.loads(args.ci.read_text()))
    print(json.dumps({k:result[k] for k in ('stage_passed','completed_model_calls','raw_correct','final_correct','harmful_checker_changes','prior_correct_regressions','failure_observation')}))
    return 0 if result['stage_passed'] else 2


if __name__=='__main__':raise SystemExit(main())
