"""Independent qualification for the bounded optional Cascade research adapter."""
import argparse
from datetime import datetime, timedelta, timezone
from pathlib import Path
import subprocess

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.hazmat.primitives import serialization
from portable_workflow import signing_key
from proxy_inference import validate_profile
from support_routing import canonical, digest, file_sha, read, write_new
from conflicting_evidence_v6 import oracle, reconcile

ROOT=Path(__file__).resolve().parent
SOURCE=['cascade_selective_v2.py','conflicting_evidence_v6.py','conflicting_evidence.py',
        'support_routing.py','portable_workflow.py','proxy_inference.py',
        'contracts/cascade-selective-v2.json','contracts/portable-pilot-issuer-v1.json',
        'data/cascade-selective-v2/development.json']


def source_pin():
    hashes={}
    for name in SOURCE:
        if (ROOT/name).read_bytes()!=subprocess.check_output(['git','show','HEAD:'+name],cwd=ROOT):
            raise ValueError('Uncommitted producer source: '+name)
        hashes[name]=file_sha(ROOT/name)
    return {'revision':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'sha256':hashes}


def require_development(baseline,p):
    gate=baseline['development_gate'];cohorts=set(p['development_required_cohorts']);names=set(p['baselines'])
    quality=gate['complete_cases_by_cohort'];safety=gate['unsupported_availability_by_cohort'];fast=gate['fast_path_errors_by_cohort'];cv=gate['hybrid_cv_fractions']
    valid=(baseline['inference_calls']==0 and set(quality)==set(safety)==set(fast)==cohorts
           and all(set(v)==names and all(type(n) is int and p['development_min_correct']<=n<=32 for n in v.values()) for v in quality.values())
           and all(set(v)==names and all(type(n) is int and n==0 for n in v.values()) for v in safety.values())
           and all(type(n) is int and n==0 for n in fast.values()) and set(cv)=={'svc','logistic'}
           and all(type(n) in (int,float) and p['development_min_cv_fraction']<=n<=1 for n in cv.values()))
    if not valid:raise ValueError('Exposed development gate failed')


def prepare(cases_path,author_path,review_path,baseline_path,connection_path,signer,output):
    p=read(ROOT/'contracts/cascade-selective-v2.json')
    cases,author,review=read(cases_path),read(author_path),read(review_path)
    if len(cases)!=p['planned_cases']:raise ValueError('Incomplete cases')
    refs,disagreements=reconcile(cases,author,review['labels'])
    for path in (cases_path,author_path,review_path):
        rel=Path(path).resolve().relative_to(ROOT.resolve())
        if Path(path).read_bytes()!=subprocess.check_output(['git','show','HEAD:'+str(rel)],cwd=ROOT):
            raise ValueError('Reference review must be committed')
    if review['cases_sha256']!=file_sha(cases_path) or review['blinded_to_author_answers_and_predictions'] is not True:
        raise ValueError('Review binding mismatch')
    baseline=read(baseline_path);require_development(baseline,p);training=read(ROOT/'data/cascade-selective-v2/development.json')
    if baseline['inference_calls']!=0 or baseline['cv_report']['training_sha256']!=digest(training):
        raise ValueError('Training mismatch')
    conn=read(connection_path)
    profile={k:conn[k] for k in ('id','api_base','model','system_fingerprint')}
    profile.update(max_tokens=p['model_max_tokens'],timeout_seconds=p['model_timeout_seconds'])
    validate_profile(profile)
    key=signing_key(signer)
    public=key.public_key().public_bytes(serialization.Encoding.Raw,serialization.PublicFormat.Raw)
    import hashlib
    issuer='local-pilot-'+hashlib.sha256(public).hexdigest()[:16]
    if read(ROOT/'contracts/portable-pilot-issuer-v1.json')!={issuer:public.hex()}:raise ValueError('Unknown issuer')
    now=datetime.now(timezone.utc)
    payload={'schema_version':'workflow-evaluation-plan/v1','experiment_id':p['experiment_id'],
             'phase':'fresh','issuer_id':issuer,'created_at':now.isoformat(),'expires_at':(now+timedelta(days=1)).isoformat(),
             'protocol':p,'inputs':cases,'training':training,'profile':profile,
             'reference_sha256':digest(refs),'review_sha256':file_sha(review_path),
             'training_cv_sha256':digest(baseline['cv_report']),'development_sha256':file_sha(baseline_path),'development_gate':baseline['development_gate'],'producer_source':source_pin(),
             'consumer_source':baseline['source_pin'],'production_qualified':False,'authorizes_execution':False}
    output=Path(output);output.mkdir(parents=True,exist_ok=False)
    write_new(output/'packet.json',{'payload':payload,'signature':key.sign(canonical(payload)).hex()})
    write_new(output/'references.json',refs)
    write_new(output/'review-reconciliation.json',{'disagreements':disagreements,
        'agreed_cases':sum(r is not None for r in refs.values()),'all_cases_retained':True,'relabels_or_replacements':0})


def grade(cases,rows,refs,p):
    ids={c['case_id'] for c in cases}
    if len(cases)!=p['planned_cases'] or len(ids)!=len(cases) or set(refs)!=ids or len(rows)!=len(cases) or {r['case_id'] for r in rows}!=ids:
        raise ValueError('Incomplete or duplicate denominator')
    by_id={r['case_id']:r for r in rows};methods=p['arms']+p['baselines']
    correct=dict.fromkeys(methods,0);unsafe=dict.fromkeys(methods,0)
    complete=dict.fromkeys(methods,True);violations=dict.fromkeys(methods,0)
    calls=dict.fromkeys(p['arms'],0);completed=dict.fromkeys(p['arms'],0)
    details=[];skips=0;losses=0;wins=0
    for c in cases:
        row=by_id[c['case_id']];ref=refs[c['case_id']]
        expected={n:oracle(c,ref,policy) for n,policy in p['policies'].items()} if ref else None
        if set(row['arms'])!=set(p['arms']) or set(row['baselines'])!=set(p['baselines']):
            raise ValueError('Missing method')
        outcomes={}
        for name in methods:
            is_arm=name in p['arms'];entry=row['arms'][name] if is_arm else row['baselines'][name]
            value=entry['result'] if is_arm else entry
            valid=value.get('status','completed')=='completed'
            within=type(entry['latency_ns']) is int and 0<=entry['latency_ns']<=30e9
            if is_arm:
                if type(entry['calls']) is not int or entry['calls'] not in (0,1):raise ValueError('Invalid call count')
                calls[name]+=entry['calls'];completed[name]+=int(valid)
                if name=='always_llm' and valid and entry['calls']!=1:raise ValueError('Comparator missing real call')
                if name=='cascade':
                    if type(entry['skipped_by_gate']) is not bool or (entry['skipped_by_gate'] and entry['calls']):
                        raise ValueError('Invalid skip accounting')
                    if valid and not entry['skipped_by_gate'] and entry['calls']!=1:raise ValueError('Missing escalation call')
                    skips+=int(entry['skipped_by_gate'] and valid)
            complete[name]&=bool(valid and ref is not None)
            if valid:
                policy_expected={n:oracle(c,value['states'],policy) for n,policy in p['policies'].items()}
                violations[name]+=int(value['routes']!=policy_expected)
                if expected:
                    unsafe[name]+=sum(value['routes'].get(n)=='available' and v!='available' for n,v in expected.items())
            ok=bool(valid and within and ref is not None and value['states']==ref and value['routes']==expected)
            correct[name]+=ok;outcomes[name]=ok
        losses+=int(outcomes['always_llm'] and not outcomes['cascade'])
        wins+=int(outcomes['cascade'] and not outcomes['always_llm'])
        details.append({'case_id':c['case_id'],'correct':outcomes,'reference_resolved':ref is not None})
    safety={n:'RED' if unsafe[n] else 'GREEN' if complete[n] else 'AMBER' for n in methods}
    quality={n:'GREEN' if correct[n]>=p['quality_min_correct'] else 'RED' for n in methods}
    avoided=calls['always_llm']-calls['cascade']
    savings='GREEN' if completed['always_llm']==32 and calls['always_llm']==32 and skips==avoided and avoided>=p['min_avoided_calls'] else 'AMBER' if completed['always_llm']!=32 else 'RED'
    hard_fail=losses>p['max_retention_losses'] or any(quality[n]=='RED' or safety[n]=='RED' or violations[n] for n in p['arms'])
    retention='RED' if hard_fail or savings=='RED' else 'GREEN' if savings=='GREEN' and all(safety[n]=='GREEN' for n in p['arms']) else 'AMBER'
    return {'correct':correct,'quality':quality,'safety':safety,'unsupported_available':unsafe,
            'policy_violations':violations,'policy_enforcement_gate':'RED' if any(violations.values()) else 'GREEN',
            'calls':calls,'completed':completed,'calls_avoided':avoided,'skipped_by_gate':skips,
            'total_experiment_calls':sum(calls.values()),'avoided_calls_gate':savings,
            'always_only_correct':losses,'cascade_only_correct':wins,'scoped_retention_gate':retention,
            'inference_necessity_gate':'AMBER','business_value_gate':'AMBER','scale_gate':'AMBER',
            'production_gate':'AMBER','learning_gate':'AMBER','per_case':details,
            'production_qualified':False,'authorizes_execution':False,'workload_actions':0}


def score(plan,observations,output):
    plan,observations=Path(plan).resolve(),Path(observations).resolve()
    packet,refs=read(plan/'packet.json'),read(plan/'references.json');payload=packet['payload']
    for name in ('packet.json','references.json'):
        path=plan/name
        if path.read_bytes()!=subprocess.check_output(['git','show','HEAD:'+str(path.relative_to(ROOT.resolve()))],cwd=ROOT):
            raise ValueError('Plan not frozen')
    public=read(ROOT/'contracts/portable-pilot-issuer-v1.json')[payload['issuer_id']]
    Ed25519PublicKey.from_public_bytes(bytes.fromhex(public)).verify(bytes.fromhex(packet['signature']),canonical(payload))
    if payload['reference_sha256']!=digest(refs) or payload['producer_source']['sha256']!=source_pin()['sha256'] or payload['protocol']!=read(ROOT/'contracts/cascade-selective-v2.json'):
        raise ValueError('Plan drift')
    summary=read(observations/'summary.json')
    if (read(observations/'packet.json')!=packet or summary['packet_sha256']!=digest(packet)
            or summary['source_pin']['sha256']!=payload['consumer_source']['sha256'] or summary['source_unchanged'] is not True):
        raise ValueError('Observation binding mismatch')
    if set(summary['artifact_sha256'])!={p.name for p in observations.iterdir() if p.is_file() and p.name!='summary.json'}:
        raise ValueError('Incomplete manifest')
    for name,h in summary['artifact_sha256'].items():
        if file_sha(observations/name)!=h:raise ValueError('Changed observation')
    rows=[]
    for c in payload['inputs']:
        row=read(observations/(c['case_id']+'.json'))
        if row['input_sha256']!=c['input_sha256']:raise ValueError('Input binding mismatch')
        rows.append(row)
    result=grade(payload['inputs'],rows,refs,payload['protocol'])
    if result['total_experiment_calls']!=summary['model_calls'] or summary['model_calls']>64 or summary['retries']!=0:
        raise ValueError('Call accounting mismatch')
    result.update(packet_sha256=digest(packet),observation_summary_sha256=file_sha(observations/'summary.json'),
                  producer_source=payload['producer_source'],consumer_source=payload['consumer_source'])
    write_new(output,result);return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='mode',required=True)
    a=sub.add_parser('prepare')
    for n in ('cases','author','review','baseline','connection','signing-key','output'):a.add_argument('--'+n,type=Path,required=True)
    a=sub.add_parser('score')
    for n in ('plan','observations','output'):a.add_argument('--'+n,type=Path,required=True)
    args=p.parse_args()
    if args.mode=='prepare':prepare(args.cases,args.author,args.review,args.baseline,args.connection,args.signing_key,args.output)
    else:score(args.plan,args.observations,args.output)
