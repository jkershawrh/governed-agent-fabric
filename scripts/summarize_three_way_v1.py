"""Audit frozen three-way trials and keep review routing separate from completion."""
import argparse
from collections import Counter
from datetime import datetime
import hashlib
import json
import math
from pathlib import Path
import statistics
import clause_decision as clause
import workload_pipeline as pipeline
from scripts.run_three_way_qualification_v1 import validate_bundles

ROOT=Path(__file__).resolve().parents[1]

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--local-dir',type=Path,required=True)
    parser.add_argument('--output-dir',type=Path,required=True)
    args=parser.parse_args()
    freeze_path=ROOT/'evidence/three-way-reference-v1/pre-run-freeze.json'
    freeze=json.loads(freeze_path.read_text());raw=(args.local_dir/'bundles.json').read_bytes()
    assert hashlib.sha256(raw).hexdigest()==freeze['local_bundles_sha256']
    assert pipeline.sources()==freeze['pipeline_sources']
    for name,sha in freeze['source_sha256'].items():
        assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==sha,name
    bundles=json.loads(raw);validate_bundles(bundles)
    report=json.loads((args.local_dir/'run/report.json').read_text())
    assert report['planned_cases']==len(bundles)==40 and report['planned_decisions']==80
    assert report['visited_cases']==40 or report['stop_reason'] is not None,'Run still active'
    assert report['unrun_decisions']==80-len(report['trials'])
    cases=[b['plan']['workloads'][0]['cases'][0] for b in bundles]
    assert [c['id'] for c in cases]==freeze['planned_case_ids']
    assert pipeline.digest(cases)==freeze['cases_sha256']
    expected={};journals=[]
    for index,bundle in enumerate(bundles):
        for w in bundle['plan']['workloads']:
            case,candidate=w['cases'][0],w['candidates'][0]
            expected[(case['id'],w['id'],candidate['id'])]=(case,candidate,w)
        directory=args.local_dir/'run'/('%02d'%(index+1))
        if (directory/'trials.jsonl').is_file():
            journals.extend(json.loads(s) for s in (directory/'trials.jsonl').read_text().splitlines())
        if (directory/'frozen-bundle.json').is_file():
            assert json.loads((directory/'frozen-bundle.json').read_text())==bundle
    assert journals==report['trials'],'Aggregate/journal mismatch'
    rows={}
    for row in report['trials']:
        key=(row['case_id'],row['workload_id'],row['candidate_id'])
        assert key in expected and key not in rows and row['trial']==1 and row['automatic_retries']==0
        case,candidate,w=expected[key]
        binding={'workload_id':w['id'],'procedure_revision':w['procedure_revision'],
            'candidate_profile_sha256':pipeline.digest(candidate['profile']),
            'cases_sha256':pipeline.digest(w['cases']),'schema_sha256':pipeline.digest(w['output_schema']),
            'budgets':w['budgets'],'split':'development'}
        assert row['binding_sha256']==pipeline.digest(binding)
        if 'output' in row:assert row['output_sha256']==pipeline.digest(row['output'])
        if row['outcome']=='completed':
            assert row['quality']==clause.verify(case,row['output'])
            assert row['local_elapsed_seconds']<=40
            if w['adapter']=='litellm-clause-three-way':
                assert row['reported_model']==freeze['profile']['model']
                assert row['reported_system_fingerprint']==freeze['profile']['system_fingerprint']
        rows[key]=row
    diagnostics=[];groups={}
    for key,(case,candidate,w) in expected.items():
        row=rows.get(key);mechanical=row['outcome'] if row else 'unrun'
        if row and row.get('model_calls_attempted') and mechanical=='completed':
            total=row.get('usage',{}).get('total_tokens')
            if type(total) is not int or not 1<=total<=4096:mechanical='context-budget-failure'
        counts=clause.outcome(case,row.get('output') if row else None,mechanical)
        disposition=('accepted_completion' if counts['accepted_completion'] else
            'correct_review_request' if counts['correct_review_request'] else
            'unrun' if mechanical=='unrun' else 'mechanical_failure' if mechanical!='completed' else
            'unnecessary_review' if row['output']['decision']=='needs_review' else 'unsupported_decision')
        diagnostics.append({'case_id':case['id'],'candidate_id':candidate['id'],
            'category':case['input']['category'],'reference':case['reference'],
            'output':row.get('output') if row else None,'outcome':mechanical,
            'disposition':disposition,**counts})
        group=groups.setdefault(candidate['id'],{'planned_cases':0,'decision_correct':0,
            'accepted_completions':0,'correct_review_requests':0,'outcomes':Counter()})
        group['planned_cases']+=1;group['decision_correct']+=int(counts['decision_correct'])
        group['accepted_completions']+=int(counts['accepted_completion'])
        group['correct_review_requests']+=int(counts['correct_review_request']);group['outcomes'][disposition]+=1
    for name,group in groups.items():
        trial_rows=[r for r in rows.values() if r['candidate_id']==name]
        elapsed=sorted(r['local_elapsed_seconds'] for r in trial_rows if r['outcome']=='completed')
        group['decision_quality_passed']=group['decision_correct']==group['planned_cases']==40 and report['stop_reason'] is None
        group['recorded_trials']=len(trial_rows)
        group['completed_serial_worker_seconds']={'total':sum(elapsed),'median':statistics.median(elapsed),
            'p95_nearest_rank':elapsed[math.ceil(.95*len(elapsed))-1],'maximum':max(elapsed)} if elapsed else None
        group['reported_prompt_tokens']=sum((r.get('usage') or {}).get('prompt_tokens') or 0 for r in trial_rows)
        group['reported_completion_tokens']=sum((r.get('usage') or {}).get('completion_tokens') or 0 for r in trial_rows)
    live=[r for r in rows.values() if r.get('model_calls_attempted')]
    gaps=[(datetime.fromisoformat(b['started_at'])-datetime.fromisoformat(a['finished_at'])).total_seconds()
          for a,b in zip(live,live[1:])]
    assert all(g>=31 for g in gaps),'Pacing violation'
    summary={'schema_version':'fabric.three-way-qualification-summary/v1','candidate_statistics':groups,
        'case_diagnostics':diagnostics,'recorded_decisions':len(rows),'unrun_decisions':80-len(rows),
        'stop_reason':report['stop_reason'],'observed_pacing':{'minimum_gap_seconds':min(gaps) if gaps else None},
        'maximum_reported_total_tokens':max((r.get('usage',{}).get('total_tokens') or 0 for r in live),default=None),
        'reference_integrity':'GREEN','reference_scope':'Owner-adopted model review; no human legal validation',
        'scope':'First use of qualification40, for development; confirmation40 untouched',
        'confirmation_candidate_calls':0,'eligible':False,'authorizes_execution':False,
        'identity':freeze['profile'],'freeze_sha256':hashlib.sha256(freeze_path.read_bytes()).hexdigest(),
        'local_report_sha256':hashlib.sha256((args.local_dir/'run/report.json').read_bytes()).hexdigest()}
    assert len(diagnostics)==80
    args.output_dir.mkdir(parents=True,exist_ok=False)
    (args.output_dir/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    (args.output_dir/'trials.jsonl').write_text(''.join(json.dumps(r,sort_keys=True)+'\n' for r in report['trials']))
    print(json.dumps({'candidate_statistics':groups,'stop_reason':report['stop_reason']},indent=2))

if __name__=='__main__':main()
