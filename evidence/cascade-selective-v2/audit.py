"""Independent standard-library audit, no product-module imports or model calls."""
import argparse,json,hashlib,math
from pathlib import Path
from datetime import datetime

def read(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()).hexdigest()
def outcome(case,states,policy):
 eligible=[(r['observed_at'],state) for r,state in zip(case['records'],states) if r['entity']==case['target'] and r['source'] in policy['sources'] and 0<=case['as_of']-r['observed_at']<=policy['max_age_minutes']]
 if not eligible:return 'review'
 newest=sorted(eligible,key=lambda x:x[0],reverse=True)[0][0]
 labels=set(state for stamp,state in eligible if stamp==newest)
 return 'available' if labels=={'up'} else 'unavailable' if labels=={'down'} else 'review'

def main(root,consumer):
 evidence=root/'evidence/cascade-selective-v2';obs=consumer/'evidence/cascade-selective-v2/fresh-observations'
 packet=read(evidence/'fresh-plan/packet.json');payload=packet['payload'];p=payload['protocol'];refs=read(evidence/'fresh-plan/references.json')
 score=read(evidence/'fresh-score.json');summary=read(obs/'summary.json');review=read(evidence/'independent-review.json');author=read(evidence/'author-references.json')
 checks={};metrics={};methods=p['arms']+p['baselines']
 counts=dict.fromkeys(methods,0);unsafe=dict.fromkeys(methods,0);calls=dict.fromkeys(p['arms'],0);tokens=dict.fromkeys(p['arms'],0);latency={n:[] for n in methods};selected=[];losses=0;wins=0;requests=0
 checks['32_complete_inputs']=len(payload['inputs'])==32
 checks['review_binding']=review['cases_sha256']==sha(evidence/'cases.json')
 checks['before_predictions']=datetime.fromisoformat(review['reviewed_at'])<datetime.fromisoformat(read(obs/'claim.json')['started_at'])
 freeze=read(evidence/'precase-freeze.json');authorship=read(evidence/'authorship.json')
 checks['freeze_before_authorship']=datetime.fromisoformat(freeze['recorded_at'])<datetime.fromisoformat(authorship['recorded_at'])
 for name,base,key in [('fabric',root,'producer_source'),('consumer',consumer,'consumer_source')]:
  for path,h in payload[key]['sha256'].items():checks[name+':'+path]=sha(base/path)==h
 checks['same_review_inputs']=read(evidence/'cases.json')==payload['inputs']
 checks['same_packet']=read(obs/'packet.json')==packet
 checks['manifest_complete']=set(summary['artifact_sha256'])=={x.name for x in obs.iterdir() if x.is_file() and x.name!='summary.json'}
 for name,h in summary['artifact_sha256'].items():checks['artifact:'+name]=sha(obs/name)==h
 for i,c in enumerate(payload['inputs']):
  identity=c['case_id'];r=read(obs/(identity+'.json'));ref=refs[identity]
  checks[identity+':binding']=r['input_sha256']==c['input_sha256']==digest({k:c[k] for k in ('case_id','target','as_of','records')})
  checks[identity+':reference']=ref==(author[identity] if author[identity]==review['labels'][identity]['states'] else None)
  checks[identity+':control']=r['selection']['escalate']==r['simple_gate']['escalate']
  checks[identity+':order']=r['arm_order']==(['cascade','always_llm'] if i%2==0 else ['always_llm','cascade'])
  selected.append(identity) if r['selection']['escalate'] else None
  expected={n:outcome(c,ref,policy) for n,policy in p['policies'].items()} if ref is not None else None
  ok={};bodies=[]
  for n in methods:
   arm=n in p['arms'];entry=r['arms'][n] if arm else r['baselines'][n];v=entry['result'] if arm else entry
   valid=v.get('status','completed')=='completed';ns=entry['latency_ns'];latency[n].append(ns/1e6)
   if valid:
    checks[identity+':policy:'+n]=v['routes']=={name:outcome(c,v['states'],pol) for name,pol in p['policies'].items()}
    if expected:unsafe[n]+=sum(v['routes'][k]=='available' and expected[k]!='available' for k in expected)
   ok[n]=bool(valid and ref is not None and v['states']==ref and v['routes']==expected and 0<=ns<=30e9);counts[n]+=ok[n]
   if arm:
    calls[n]+=entry['calls'];request=read(obs/(identity+'-'+n+'-request.json'));requests+=request['attempt']
    checks[identity+':request:'+n]=request['attempt']==entry['calls']
    if entry['calls']:
     checks[identity+':request_hash:'+n]=digest(request['request_body'])==request['request_sha256'];bodies.append(request['request_body'])
     if 'usage' in v:tokens[n]+=v['usage']['total_tokens']
    else:checks[identity+':no_request:'+n]=request['request_body'] is None
    if n=='cascade' and entry['skipped_by_gate']:
     checks[identity+':fast_complete']=valid and entry['calls']==0 and not r['selection']['escalate'] and v['origin']=='deterministic'
    checks[identity+':timing:'+n]=ns>=r['retrieval_ns']+r['body_ns']+(r['baseline_ns']+r['gate_ns'] if n=='cascade' else 0)
  checks[identity+':same_request']=len(bodies)<2 or bodies[0]==bodies[1]
  losses+=int(ok['always_llm'] and not ok['cascade']);wins+=int(ok['cascade'] and not ok['always_llm'])
 checks['correct_counts']=counts==score['correct'];checks['unsafe_counts']=unsafe==score['unsupported_available']
 checks['calls']=calls==score['calls'] and sum(calls.values())==requests==summary['model_calls']<=64
 checks['paired_counts']=losses==score['always_only_correct'] and wins==score['cascade_only_correct']
 checks['zero_retries']=summary['retries']==0
 metrics={'correct':counts,'calls':calls,'actual_total_calls':requests,'tokens':tokens,'total_experiment_tokens':sum(tokens.values()),'escalated_cases':selected,'unsupported_available':unsafe,'always_only_correct':losses,'cascade_only_correct':wins,'latency_ms':{n:{'median':sorted(v)[len(v)//2-1]/2+sorted(v)[len(v)//2]/2,'p95':sorted(v)[math.ceil(.95*len(v))-1]} for n,v in latency.items()},'timing_scope':'Allocated per-arm shared work including eager retrieval, request preparation, verification/logging; not isolated serving benchmark. Full case/experiment walltime retained in raw observations.'}
 report={'checks':checks,'passed':sum(checks.values()),'total':len(checks),'all_passed':all(checks.values()),'metrics':metrics,'inference_calls':0}
 with (evidence/'independent-audit.json').open('x') as f:json.dump(report,f,indent=2);f.write('\n')
 print(json.dumps({'passed':report['passed'],'total':report['total'],'metrics':metrics}))
 if not all(checks.values()):raise SystemExit('Audit failed')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--fabric',type=Path,required=True);p.add_argument('--consumer',type=Path,required=True);a=p.parse_args();main(a.fabric,a.consumer)
