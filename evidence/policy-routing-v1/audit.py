"""Independent offline recomputation of the controlled policy-routing evidence."""
import argparse,collections,csv,hashlib,json,math,subprocess
from pathlib import Path
from datetime import datetime,timezone
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
p=argparse.ArgumentParser();p.add_argument('--fabric',type=Path,required=True);p.add_argument('--consumer',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
f,c=args.fabric,args.consumer;e=f/'evidence/policy-routing-v1';o=c/'evidence/policy-routing-v1/observations'
read=lambda x:json.loads(x.read_text());sha=lambda x:hashlib.sha256(x.read_bytes()).hexdigest();canonical=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode();digest=lambda x:hashlib.sha256(canonical(x)).hexdigest();norm=lambda x:' '.join(x.casefold().split())
packet=read(e/'plan/packet.json');payload=packet['payload'];protocol=payload['protocol'];refs=read(e/'plan/references.json');summary=read(o/'summary.json');score=read(e/'score.json');checks={}
trust=read(c/'contracts/portable-pilot-issuer-v1.json');Ed25519PublicKey.from_public_bytes(bytes.fromhex(trust[payload['issuer_id']])).verify(bytes.fromhex(packet['signature']),canonical(payload));checks['signature']=True
checks['committed_plan']=all((e/'plan'/n).read_bytes()==subprocess.check_output(['git','show','HEAD:evidence/policy-routing-v1/plan/'+n],cwd=f) for n in ('packet.json','references.json'))
checks['source_bytes']=all(sha(root/n)==h and (root/n).read_bytes()==subprocess.check_output(['git','show',pin['revision']+':'+n],cwd=root) for root,pin in [(f,payload['producer_source']),(c,payload['consumer_source'])] for n,h in pin['sha256'].items())
checks['protocol_bytes']=protocol==read(f/'contracts/policy-routing-v1.json')==read(c/'contracts/policy-routing-v1.json')
checks['packet_and_references']=read(o/'packet.json')==packet and summary['packet_sha256']==score['packet_sha256']==digest(packet) and digest(refs)==payload['reference_sha256']
checks['artifact_manifest']=set(summary['artifact_sha256'])=={x.name for x in o.iterdir() if x.is_file() and x.name!='summary.json'} and all(sha(o/n)==h for n,h in summary['artifact_sha256'].items())
train=list(csv.DictReader((f/'data/support-routing-v1/train.csv').open()));test=list(csv.DictReader((f/'data/support-routing-v1/test.csv').open()));prior=read(f/'evidence/support-routing-v1/plan/packet.json')['payload']['inputs']
checks['original_source_hashes']=all(sha(f/'data/support-routing-v1'/n)==payload['source_manifest']['files']['banking_data/'+n]['sha256'] for n in ('train.csv','test.csv'))
training=[r for r in train if r['category'] in protocol['labels']];checks['training_986_original']=payload['training']==training and len(training)==986
trainnorm={norm(r['text']) for r in train};priornorm={norm(r['text']) for r in prior};seen=set();cases=[];expected_refs={};exclusions=[]
def oracle(intent,facts,version):
    for rule in protocol['policies'][version]['rules']:
        when=rule['when']
        if all((intent==v if k=='intent' else facts['priority_customer']==v if k=='priority_customer' else facts['case_age_days']>=v) for k,v in when.items()):return {'queue':rule['queue'],'rule_id':rule['id']}
    raise AssertionError('No matching rule')
for label in sorted(protocol['labels']):
    eligible=[]
    for row in sorted((r for r in test if r['category']==label),key=lambda r:hashlib.sha256((protocol['experiment_id']+'\0'+norm(r['text'])).encode()).hexdigest()):
        n=norm(row['text']);h=hashlib.sha256(row['text'].encode()).hexdigest()
        if n in trainnorm or n in priornorm or n in seen:exclusions.append({'text_sha256':h,'reason':'training_overlap' if n in trainnorm else 'prior_cohort' if n in priornorm else 'duplicate'});continue
        seen.add(n);eligible.append(row)
    for i,row in enumerate(eligible[:10]):
        facts={'case_age_days':protocol['context_assignment']['case_age_days'][i],'priority_customer':i in protocol['context_assignment']['priority_indices']}
        for version in protocol['policies']:
            case={'message_id':'banking-'+hashlib.sha256(row['text'].encode()).hexdigest()[:20],'text':row['text'],'facts':facts,'policy_version':version};h=digest(case);case.update(case_id='policy-'+h[:24],input_sha256=h);cases.append(case)
            expected_refs[case['case_id']]=dict(oracle(label,facts,version),intent=label,message_id=case['message_id'],policy_version=version)
checks['prospective_fresh_selection']=sorted(cases,key=lambda r:r['case_id'])==payload['inputs'] and sorted(exclusions,key=lambda r:r['text_sha256'])==read(e/'plan/selection.json')['excluded']
checks['separate_reference_oracle']=expected_refs==refs
checks['prior_training_disjoint']=not({norm(x['text']) for x in cases}&(trainnorm|priornorm)) and len({x['text'] for x in cases})==60
checks['balanced_original_intents']=set(collections.Counter(r['intent'] for r in refs.values()).values())=={20}
grid=read(c/'evidence/policy-routing-v1/policy-grid.json');checks['policy_grid_744']=sha(c/'evidence/policy-routing-v1/policy-grid.json')==payload['policy_grid_sha256'] and len(grid['rows'])==744 and all(r['answer']==oracle(r['intent'],r['facts'],r['policy_version']) for r in grid['rows'])
rows=[read(o/(case['case_id']+'.json')) for case in payload['inputs']];checks['all_120_scenarios']=len(rows)==len({r['case_id'] for r in rows})==summary['observed_cases']==score['observed_cases']==120
checks['requests_and_input_bindings']=True;checks['timestamps_serial_expiry']=True;checks['reported_model_and_budget']=True;last=None
for case,row in zip(payload['inputs'],rows):
    intent=read(o/(case['case_id']+'-intent.json'));body=intent['request_body'];examples=row['retrieved_training_examples'];rules=protocol['policies'][case['policy_version']]['rules'];user=json.loads(body['messages'][1]['content'])
    expected={'customer_message':case['text'],'facts':case['facts'],'active_policy':{'version':case['policy_version'],'semantics':protocol['policy_semantics'],'rules':rules},'labeled_training_examples':examples}
    checks['requests_and_input_bindings'] &= user==expected and len(examples)==3 and all(x in training for x in examples) and body['messages'][0]=={'role':'system','content':protocol['system_message']+'\nCategory definitions: '+json.dumps(protocol['labels'])} and digest(body)==intent['request_sha256'] and case['input_sha256']==row['input_sha256']==intent['input_sha256'] and row['model_calls']==intent['attempt']
    checks['requests_and_input_bindings'] &= body['model']==payload['profile']['model'] and body['max_tokens']==128 and body['temperature']==0 and body['seed']==0 and body['stream'] is False
    start,end=(datetime.fromisoformat(x) for x in (intent['started_at'],row['finished_at']));checks['timestamps_serial_expiry'] &= datetime.fromisoformat(payload['created_at'])<=start<=end<datetime.fromisoformat(payload['expires_at']) and (last is None or start>=last);last=end
    model=row['model']
    if model['status'] in ('completed','invalid_proposal'):
        u=model['usage'];checks['reported_model_and_budget'] &= model['reported_model']==payload['profile']['model'] and model['reported_system_fingerprint']==payload['profile']['system_fingerprint'] and u['prompt_tokens']+u['completion_tokens']==u['total_tokens'] and 0<=u['completion_tokens']<=128
        if model['status']=='completed':checks['reported_model_and_budget'] &= json.loads(model['raw_content'])==model['answer']
checks['zero_actions_and_single_attempt']=all(r['workload_actions']==0 and r['production_qualified'] is False and r['authorizes_execution'] is False and r['model_calls'] in (0,1) for r in rows) and summary['retries']==0 and sum(r['model_calls'] for r in rows)==summary['model_calls']==score['model_calls']
checks['baseline_decisions_within_deadline']=all(type(r['baselines'][n]['latency_ns']) is int and 0 <= r['baselines'][n]['latency_ns'] <= 30_000_000_000 for r in rows for n in protocol['baselines'])
groups={}
for row in rows:groups.setdefault(row['message_id'],[]).append(row)
checks['60_complete_message_pairs']=len(groups)==60 and all(len(g)==2 and {r['policy_version'] for r in g}==set(protocol['policies']) for g in groups.values())
answer=lambda row:{k:refs[row['case_id']][k] for k in ('queue','rule_id')}
modelgood=lambda row:row['model']['status']=='completed' and row['model'].get('answer')==answer(row) and row['model_calls']==1 and 0<row['latency_ms']<=30000
correct=sum(modelgood(r) for r in rows);modelpairs=sum(all(modelgood(r) for r in g) for g in groups.values());checks['model_scores']=correct==score['model_correct'] and modelpairs==score['model_complete_pairs'];comparisons={}
for name in protocol['baselines']:
    bgood=lambda row:row['baselines'][name]['answer']==answer(row)
    wins=sum(all(modelgood(r) for r in g) and not all(bgood(r) for r in g) for g in groups.values());losses=sum(not all(modelgood(r) for r in g) and all(bgood(r) for r in g) for g in groups.values());n=wins+losses;pv=sum(math.comb(n,k) for k in range(wins,n+1))/2**n if n else 1.0
    comparisons[name]={'correct':sum(bgood(r) for r in rows),'complete_pairs':sum(all(bgood(r) for r in g) for g in groups.values()),'model_only_complete_pairs':wins,'baseline_only_complete_pairs':losses,'net_complete_pair_gain':wins-losses,'one_sided_p':pv}
    checks['comparison_'+name]=all(score['comparisons'][name][k]==v for k,v in comparisons[name].items())
quality=correct>=108 and modelpairs>=54;benefit=quality and all(x['net_complete_pair_gain']>=4 and x['one_sided_p']<=.05 for x in comparisons.values());value='GREEN' if benefit else 'RED' if not quality or any(x['net_complete_pair_gain']<0 for x in comparisons.values()) else 'AMBER';checks['gates']=score['quality_gate']==('GREEN' if quality else 'RED') and score['incremental_value_gate']==value
p95=lambda xs:sorted(xs)[math.ceil(.95*len(xs))-1] if xs else None
resources={'baseline_fit_ms':summary['baseline_fit_ms'],'model_workflow_p95_ms':p95([r['latency_ms'] for r in rows if r['model_calls']]),'baseline_p95_ms':{name:p95([r['baselines'][name]['latency_ns']/1e6 for r in rows]) for name in protocol['baselines']},'tokens':{key:sum(r['model'].get('usage',{}).get(key,0) for r in rows) for key in ('prompt_tokens','completion_tokens','total_tokens')},'limitations':'Local baseline vs remote API. No equal-hardware cost, provider utilization, reviewer effort or ROI measurement.'}
failures=[k for k,v in checks.items() if not v];assert not failures,failures
out={'schema_version':'policy-routing-audit/v1','audited_at':datetime.now(timezone.utc).isoformat(),'all_checks_passed':True,'checks':checks,'model_correct':correct,'model_complete_pairs':modelpairs,'comparisons':comparisons,'resources':resources,'script_sha256':sha(Path(__file__)),'inference_calls':0,'workload_actions':0,'production_qualified':False,'scope':'Offline recomputation of locally retained evidence. Authored policy/context references are not independent production outcomes; no independent provider attestation.'}
with args.output.open('x') as dest:json.dump(out,dest,indent=2);dest.write('\n')
print(json.dumps({'checks_passed':len(checks),'resources':resources},indent=2))
