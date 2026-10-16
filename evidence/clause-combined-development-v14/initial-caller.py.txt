"""Single-attempt combined literal-fact and monthly-scope development study."""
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
import clause_broader_development_v11 as history
import clause_combined_worker_v13 as worker
from clause_observed_comparison_v10 import candidate, observer, require, sha, encoded, exclusive, timestamp, canonical, now

ROOT = Path(__file__).resolve().parent
CLAIM_ROOT = ROOT.parent/'.clause-decision-experiment-claims'
IDENTITY = 'clause-combined-development-v13'
require_ready = observed.require_ready
CASE_DIGEST = 'a39b26936bb19d73ec973709956c9bbae2c1bab1b1707d82d3c49078d9b11ff7'
INPUTS = {'contracts/clause-single-fact-contrasts-v12.json': 'e0d9c1b7226b2a8815a35906f9cc2a2928157005580f284d1459b7d04cb71c65'}
PREREQUISITES = {
    "evidence/clause-broader-development-v11/pre-run-freeze.json": "b15ba10dcac09bbca4051a1a1d60236db0f63cde41dfa77e635b34fe9b56a147",
    "evidence/clause-broader-development-v11/results/summary.json": "33f16f19c35c10724f0f367fdb7669a05d62bacaeac5ea69416ddfdc3498102d",
    "evidence/clause-broader-development-v11/results/trials.jsonl": "05cbc664be4c92e6aff06d2203a0795b43456c292dfb881bcef7abfb736b3977",
    "evidence/clause-broader-development-v11/results/experiment-started.json": "c57259d3193ae8f8e2c0149577cb1713b6ff81e2bf235f7ca35d55320c510e3a",
    "evidence/clause-broader-development-v11/results/integrity-check.json": "a903fef6e67a6343cddfe93232205d27ea2c407116b2f142c64e2c606a157eb9",
    "evidence/clause-broader-development-v11/results/ci-before-dispatch.json": "f53624c2fa9adcdd738c75ba938cf4f8b0f1ccfcb997601bab0931277dbf74fe",
    "evidence/clause-broader-development-v11/results/multiduration-failure-diagnosis.json": "48cfd5f92db29ed12a279cc16ec33706cea27926d6d47b5abd220fefccd9ebd0",
    "evidence/clause-single-fact-v12/feasibility-counterexample.json": "23ada5b77df27d2dfcaef6f88bebf19e5fe38eb0b3f8b5277ba13e20f21fe70a",
    "evidence/clause-term-scope-v1/replay-summary.json": "bddae3f8426bdbb80c67db27458d6b498531e7f91cfc7e1a4ee05b54e589a057",
    "evidence/clause-term-scope-v1/replay-results.json": "0d8da26a15b5decdfb570db68262629f27f691cc07c6736d0f068454dda03a3f",
    "evidence/clause-term-scope-v1/authored-fixture-results.json": "5511a2c08890d689e8a39a42b2d305bae992e79db4e3993e8b63182256088295",
    "evidence/clause-term-scope-v1/integrity-check.json": "2d9e1168af3a7afc644b040f79869f0f7c8dac3d6d1cd6a2bbf8c4d78c57ada7",
    "evidence/clause-term-scope-v1/validation-matrix.json": "c64390b13b157120faaa4150fc12740db3aae1b8fb6cce9033bc8d85a8553154"
}

def read(name):
    return json.loads((ROOT/name).read_text())


def verify_pins(pins):
    require(all(sha(ROOT/name)==pin for name,pin in pins.items()),'Pinned evidence or input changed')


def cases():
    verify_pins(INPUTS)
    result=history.cases();by_id={case['id']:case for case in result};paired=candidate.cases()
    for case in paired:
        if case['id'] in by_id:
            require(case['input']==by_id[case['id']]['input'] and case['reference']==by_id[case['id']]['reference'],
                    'Overlapping input or reference mismatch')
    result += [case for case in paired if case['id'] not in by_id]
    require(len(result)==65,'Historical union changed')
    authored=read('contracts/clause-single-fact-contrasts-v12.json')['cases']
    result += authored
    require(len(authored)==8 and len(result)==73 and len({case['id'] for case in result})==73
            and len({canonical(case['input']) for case in result})==73
            and candidate.pipeline.digest(result)==CASE_DIGEST,'Complete development coverage or references changed')
    return result


def prior_history(profile):
    verify_pins(PREREQUISITES)
    selected=cases()[:65];broader=[json.loads(line) for line in (ROOT/'evidence/clause-broader-development-v11/results/trials.jsonl').read_text().splitlines()]
    paired=[json.loads(line) for line in (ROOT/'evidence/clause-observed-comparison-v10/results/trials.jsonl').read_text().splitlines()]
    require(len(broader)==49 and len(paired)==36,'Historical denominator changed')
    sources={row['case_id']:('v11',index,row) for index,row in enumerate(broader)}
    require(len(sources)==49,'Historical duplicate identity')
    for index,row in enumerate(paired):
        if row['arm']=='treatment' and row['case_id'] not in sources:sources[row['case_id']]=('v10_treatment',index,row)
    require(set(sources)=={case['id'] for case in selected},'Historical selected coverage changed')
    result=[]
    for case in selected:
        phase,index,row=sources[case['id']]
        require(row['outcome']=='completed','Historical outcome incomplete')
        candidate.validate_result(case['input'],profile,'treatment',row['result'])
        result.append({'case_id':case['id'],'phase':phase,'source_row':index,'input_sha256':candidate.pipeline.digest(case['input']),
                       'reference':case['reference'],'result':row['result'],'correct':row['result']['answer']==case['reference']})
    require(len(result)==65 and sum(row['correct'] for row in result)==64
            and [row['case_id'] for row in result if not row['correct']]==['CUAD-1e2ff3ce5cee6a26'],
            'Historical correct or failed outcomes changed')
    return result


def verify_prerequisite(profile):
    verify_pins(PREREQUISITES);history.verify_prerequisite()
    frozen=read('evidence/clause-broader-development-v11/pre-run-freeze.json');verify_pins(frozen['source_sha256'])
    folder='evidence/clause-broader-development-v11/results/'
    summary=read(folder+'summary.json');marker=read(folder+'experiment-started.json')
    integrity=read(folder+'integrity-check.json');ci=read(folder+'ci-before-dispatch.json')
    rows=[json.loads(line) for line in (ROOT/(folder+'trials.jsonl')).read_text().splitlines()]
    reconstructed=history.summarize(history.plan_for(profile),rows)
    require(canonical(reconstructed)==canonical(summary) and summary['stage_passed'] is False
            and summary['completed_model_calls']==49 and summary['final_correct']==48 and summary['unrun_model_calls']==0,
            'Complete v11 failure cannot be reconstructed')
    require(integrity['audit_processes']==2 and integrity['all_three_artifacts_byte_identical'] is True
            and integrity['frozen_sources_unchanged'] is True and integrity['frozen_source_files']==71
            and integrity['freeze_sha256']==sha(ROOT/'evidence/clause-broader-development-v11/pre-run-freeze.json')
            and all(sha(ROOT/folder/name)==pin for name,pin in integrity['artifact_sha256'].items()),'V11 audit proof changed')
    require(marker['attempt_consumed'] is True and marker['automatic_retries']==0
            and marker['freeze_sha256']==integrity['freeze_sha256']
            and ci['headSha']==marker['head_sha'] and ci['status']=='completed' and ci['conclusion']=='success'
            and timestamp(frozen['at'])<=timestamp(ci['observed_at'])<=timestamp(marker['at'])<=timestamp(rows[0]['started_at']),
            'V11 claim or CI proof changed')
    component=read('evidence/clause-term-scope-v1/validation-matrix.json')
    verify_pins(component['source_sha256']);verify_pins(component['evidence_sha256'])
    replay=read('evidence/clause-term-scope-v1/replay-summary.json');verify_pins(replay['source_sha256'])
    audit=read('evidence/clause-term-scope-v1/integrity-check.json')
    require(all(sha(ROOT/'evidence/clause-term-scope-v1'/name)==pin for name,pin in audit['artifact_sha256'].items())
            and audit['historical_response_instances_reconstructed']==223 and audit['new_regressions']==0
            and replay['historical_response_instances']==223 and replay['historical_correct']==219
            and replay['historical_answer_changes']==0 and replay['new_historical_regressions']==0
            and replay['authored_cases']==8 and replay['authored_correct']==9 and replay['new_model_calls']==0
            and component['repository_regression']['tests']==543 and component['repository_regression']['color']=='GREEN'
            and all(method['color']=='GREEN' for method in component['methods'].values()),'Offline component prerequisite changed')
    counterexample=read('evidence/clause-single-fact-v12/feasibility-counterexample.json');verify_pins(counterexample['source_sha256'])
    require(counterexample['candidate_live_stage']=='UNRUN' and counterexample['prompt_only_feasibility']=='RED'
            and counterexample['new_model_calls']==0 and len(counterexample['rows'])==2,'Prompt-only counterexample changed')
    for row in counterexample['rows']:
        require(candidate.checker.check(row['input'],row['raw'])==row['result'] and row['correct'] is False,
                'Prompt-only failure cannot be reconstructed')
    for source,snapshot in [('docs/clause-single-fact-v12.md','evidence/clause-single-fact-v12/declared-protocol.md.txt'),
                            ('docs/clause-term-scope-v1.md','evidence/clause-term-scope-v1/declared-protocol.md.txt')]:
        require((ROOT/source).read_bytes()==(ROOT/snapshot).read_bytes(),'Original component protocol changed')
    prior_history(profile)


def require_runtime_profile(profile):
    candidate.validate_profile(profile)
    frozen=read('evidence/clause-broader-development-v11/pre-run-freeze.json')
    require(candidate.pipeline.digest(profile)==frozen['profile_sha256'],'Runtime must match the original v11/v10 profile')


def plan_for(profile):
    require_runtime_profile(profile);selected=cases()
    return {'profile':profile,'cases':selected,'prior_history':prior_history(profile),
            'slots':[{'case_id':case['id'],'procedure_revision':worker.PROCEDURE,
                      'group':'prior_broader' if index<49 else 'prior_paired' if index<65 else 'authored',
                      'messages_sha256':candidate.pipeline.digest(worker.build_messages(case['input']))}
                     for index,case in enumerate(selected)]}


def source_hashes():
    names=['clause_combined_development_v13.py','clause_combined_worker_v13.py',
           'tests/test_clause_combined_development_v13.py','tests/test_clause_combined_worker_v13.py',
           'docs/clause-combined-development-v13.md']+list(INPUTS)+list(PREREQUISITES)
    component=read('evidence/clause-term-scope-v1/validation-matrix.json')
    return {**history.source_hashes(),**component['source_sha256'],**{name:sha(ROOT/name) for name in names}}


def validated_observation(data,profile,value):
    require(isinstance(value,dict) and set(value)=={'outcome','result','diagnostics'},'Observation fields changed')
    if value['outcome']=='completed':
        require(value['diagnostics'] is None,'Completed diagnostic conflict');worker.validate_result(data,profile,value['result'])
    else:observed.validated_observation(data,profile,'treatment',value)
    return value


def execute_one(data,profile):
    value=worker.run_worker(data,profile)
    try:return validated_observation(data,profile,value)
    except Exception:return observer.uncertain('invalid_worker_protocol')


def freeze_record(plan,at):
    timestamp(at)
    require(canonical(plan)==canonical(plan_for(plan['profile'])),'Exact combined plan changed')
    profile=plan['profile']
    return {'schema_version':IDENTITY,'at':at,'source_sha256':source_hashes(),
            'plan_sha256':hashlib.sha256(encoded(plan)).hexdigest(),'cases_sha256':CASE_DIGEST,
            'prior_history_sha256':candidate.pipeline.digest(plan['prior_history']),
            'profile_sha256':candidate.pipeline.digest(profile),'profile':{k:v for k,v in profile.items() if k!='api_base'},
            'destination_sha256':hashlib.sha256(profile['api_base'].encode()).hexdigest(),
            'planned_cases':73,'planned_model_calls':73,'planned_baseline_decisions':73,
            'completion_gap_seconds':31,'worker_deadline_seconds':40,'automatic_retries':0,'authorizes_execution':False}


def prepare(profile,local,freeze):
    local,freeze=Path(local),Path(freeze)
    if local.exists() or freeze.exists() or (CLAIM_ROOT/(IDENTITY+'.json')).exists():
        raise FileExistsError('Combined stage already prepared or consumed')
    verify_prerequisite(profile);plan=plan_for(profile);record=freeze_record(plan,now())
    local.mkdir(parents=True,mode=0o700);exclusive(local/'plan.json',encoded(plan))
    freeze.parent.mkdir(parents=True,exist_ok=True);exclusive(freeze,encoded(record))
    return record


def load(local,freeze):
    record=json.loads(Path(freeze).read_text())
    raw=(Path(local)/'plan.json').read_bytes();plan=json.loads(raw);verify_prerequisite(plan['profile'])
    require(hashlib.sha256(raw).hexdigest()==record.get('plan_sha256'),'Plan bytes changed')
    require(canonical(record)==canonical(freeze_record(plan,record.get('at'))),'Frozen combined contract or source changed')
    return plan


def summarize(plan,rows):
    require(canonical(plan)==canonical(plan_for(plan['profile'])),'Combined scoring plan changed')
    require(isinstance(rows,list) and 0<len(rows)<=73,'Missing or extra rows')
    totals=Counter(planned=73,completed=0,raw_correct=0,final_correct=0,automatic_completions=0,correct_reviews=0,
                   unnecessary_reviews=0,beneficial_checker_changes=0,harmful_checker_changes=0)
    groups={name:Counter(dict(totals,planned=count)) for name,count in [('prior_broader',49),('prior_paired',16),('authored',8)]}
    prior={r['case_id']:r for r in plan['prior_history']};regressions=[];decisions=[];last_finished=None
    for index,row in enumerate(rows):
        case=plan['cases'][index];slot=plan['slots'][index]
        require(isinstance(row,dict) and set(row)=={'case_id','started_at','finished_at','outcome','result','diagnostics'}
                and row['case_id']==case['id'],'Row coverage or order changed')
        started,finished=timestamp(row['started_at']),timestamp(row['finished_at'])
        require(finished>=started and (last_finished is None or (started-last_finished).total_seconds()>=31),'Timing or pacing changed')
        last_finished=finished
        validated_observation(case['input'],plan['profile'],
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
            if case['id'] in prior and prior[case['id']]['correct'] and not correct:regressions.append(case['id'])
            decisions.append({'case_id':case['id'],'reference':case['reference'],'raw':result['raw_model_answer'],
                              'final':result['answer'],'correct':correct,'historical_final':prior[case['id']]['result']['answer'] if case['id'] in prior else None,
                              'historical_correct':prior[case['id']]['correct'] if case['id'] in prior else None})
        else:require(index==len(rows)-1,'Rows follow a mechanical stop')
    require(len(rows)==73 or rows[-1]['outcome']!='completed','Successful-tail outcomes missing')
    baseline=[{'case_id':c['id'],'answer':candidate.clause.baseline(c['input']),'reference':c['reference'],
               'correct':candidate.clause.baseline(c['input'])==c['reference']} for c in plan['cases']]
    return {'schema_version':IDENTITY+'-summary','planned_cases':73,'planned_model_calls':73,
            'attempted_model_slots':len(rows),'completed_model_calls':totals['completed'],'unrun_model_calls':73-len(rows),
            'automatic_retries':0,**dict(totals),'group_statistics':{k:dict(v) for k,v in groups.items()},
            'prior_history_correct':64,'prior_history_planned':65,'prior_correct_regressions':regressions,
            'decisions':decisions,'baseline':baseline,'failure_observation':rows[-1]['diagnostics'],
            'rows_sha256':candidate.pipeline.digest(rows),
            'stage_passed':totals['completed']==73 and totals['final_correct']==73 and totals['harmful_checker_changes']==0 and not regressions,
            'fresh_quality_gate':'AMBER','eligible':False,'authorizes_execution':False,
            'scope':'Exposed combined development; historical comparison is not simultaneous control; no fresh quality, scale, value or learning qualification'}


def claim(local,freeze,head):
    if (CLAIM_ROOT/(IDENTITY+'.json')).exists():raise FileExistsError('Combined attempt already consumed')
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
        row.update(execute_one(case['input'],plan['profile']));row['finished_at']=now()
        last_finished=time.monotonic()
        if row['outcome']=='completed' and (timestamp(row['finished_at'])-timestamp(row['started_at'])).total_seconds()>40:
            row.update(observer.uncertain('worker_deadline','validation','deadline_exceeded'))
        with (local/'trials.jsonl').open('a') as stream:
            stream.write(json.dumps(row)+'\n');stream.flush();os.fsync(stream.fileno())
        print(json.dumps({'recorded_slots':index+1,'planned_slots':73,'outcome':row['outcome'],'diagnostics':row['diagnostics']}),flush=True)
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
        record=prepare(profile,args.local_dir,args.freeze);print(json.dumps({'planned_model_calls':73,'new_model_calls':0}));return 0
    require(args.ci is not None and profile==load(args.local_dir,args.freeze)['profile'],'CI or matching connection missing')
    os.environ.update(FOLSOM_PROXY_API_BASE=profile['api_base'],FOLSOM_PROXY_KEY_FILE=connection['api_key_file'],FOLSOM_PROXY_INFERENCE_ENABLED='1')
    result=run(args.local_dir,args.freeze,json.loads(args.ci.read_text()))
    print(json.dumps({k:result[k] for k in ('stage_passed','completed_model_calls','raw_correct','final_correct','harmful_checker_changes','prior_correct_regressions','failure_observation')}))
    return 0 if result['stage_passed'] else 2


if __name__=='__main__':raise SystemExit(main())
