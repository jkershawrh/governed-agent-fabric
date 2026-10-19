"""Offline audit of retained support-routing evidence. Makes no inference calls."""
import argparse, collections, csv, hashlib, json, math, subprocess
from datetime import datetime, timezone
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

parser=argparse.ArgumentParser();parser.add_argument('--fabric',type=Path,required=True);parser.add_argument('--consumer',type=Path,required=True);parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
fabric,consumer=args.fabric,args.consumer
read=lambda p:json.loads(p.read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
canonical=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
digest=lambda x:hashlib.sha256(canonical(x)).hexdigest()
norm=lambda x:' '.join(x.casefold().split())
plan=fabric/'evidence/support-routing-v1/plan';obs=consumer/'evidence/support-routing-v1/observations'
packet=read(plan/'packet.json');p=packet['payload'];protocol=p['protocol'];refs=read(plan/'references.json');summary=read(obs/'summary.json');score=read(fabric/'evidence/support-routing-v1/score.json')
checks={}
checks['identical_protocols']=protocol==read(fabric/'contracts/support-routing-v1.json')==read(consumer/'contracts/support-routing-v1.json')
trust=read(consumer/'contracts/portable-pilot-issuer-v1.json')
Ed25519PublicKey.from_public_bytes(bytes.fromhex(trust[p['issuer_id']])).verify(bytes.fromhex(packet['signature']),canonical(p));checks['signature_verified']=True
checks['reference_digest']=digest(refs)==p['reference_sha256']
checks['packet_binding']=read(obs/'packet.json')==packet and digest(packet)==summary['packet_sha256']==score['packet_sha256']
checks['source_bytes']=all(sha(root/name)==value and (root/name).read_bytes()==subprocess.check_output(['git','show',pin['revision']+':'+name],cwd=root) for root,pin in [(fabric,p['producer_source']),(consumer,p['consumer_source'])] for name,value in pin['sha256'].items())
checks['committed_plan']=all((plan/name).read_bytes()==subprocess.check_output(['git','show','HEAD:'+str((plan/name).relative_to(fabric))],cwd=fabric) for name in ('packet.json','references.json'))
checks['artifact_hashes']=all(sha(obs/name)==value for name,value in summary['artifact_sha256'].items())
manifest=p['source_manifest'];data=fabric/'data/support-routing-v1'
checks['upstream_data_hashes']=all(sha(data/name)==manifest['files']['banking_data/'+name]['sha256'] for name in ('train.csv','test.csv'))
train=list(csv.DictReader((data/'train.csv').open()));test=list(csv.DictReader((data/'test.csv').open()))
selected_training=[x for x in train if x['category'] in protocol['labels']]
checks['all_986_training_examples']=p['training']==selected_training and len(selected_training)==986
trainnorm={norm(x['text']) for x in train};testmap={hashlib.sha256(x['text'].encode()).hexdigest():x for x in test}
checks['original_independent_labels']=all(testmap[c['input_sha256']]['category']==refs[c['case_id']] and testmap[c['input_sha256']]['text']==c['text'] for c in p['inputs'])
checks['unique_disjoint_inputs']=len(p['inputs'])==len({norm(x['text']) for x in p['inputs']})==72 and not (trainnorm & {norm(x['text']) for x in p['inputs']})
checks['no_test_answers_in_inputs']=all(set(x)=={'case_id','text','input_sha256'} for x in p['inputs'])
checks['twelve_per_original_label']=set(collections.Counter(refs.values()).values())=={12} and set(refs.values())==set(protocol['labels'])
# Independently reconstruct prospective hash selection, including exclusions.
seen=set();selected=set();excluded=[]
for label in sorted(protocol['labels']):
    eligible=[]
    for row in sorted((x for x in test if x['category']==label), key=lambda x: hashlib.sha256((protocol['experiment_id']+'\0'+norm(x['text'])).encode()).hexdigest()):
        h=hashlib.sha256(row['text'].encode()).hexdigest();n=norm(row['text'])
        if n in trainnorm or n in seen:excluded.append({'input_sha256':h,'reason':'train_overlap' if n in trainnorm else 'duplicate'});continue
        seen.add(n);eligible.append(h)
    selected.update(eligible[:12])
checks['prospective_selection']=selected=={x['input_sha256'] for x in p['inputs']} and sorted(excluded,key=lambda x:x['input_sha256'])==read(plan/'selection.json')['excluded']
rows=[read(obs/(c['case_id']+'.json')) for c in p['inputs']]
checks['complete_denominator']=len(rows)==summary['observed_cases']==summary['model_calls']==score['observed_cases']==72 and len({r['case_id'] for r in rows})==72
checks['single_attempt_zero_actions']=all(r['model_calls']==1 and r['workload_actions']==0 and r['production_qualified'] is False and r['authorizes_execution'] is False for r in rows) and summary['retries']==0
checks['exact_intents_and_prompts']=True;checks['timestamps_and_identity']=True
for case,row in zip(p['inputs'],rows):
    intent=read(obs/(case['case_id']+'-intent.json'));model=row['model']
    examples=row['retrieved_training_examples']
    expected_messages=[{'role':'system','content':protocol['system_message']+'\nAllowed categories:\n'+json.dumps(protocol['labels'])},{'role':'user','content':json.dumps({'labeled_training_examples':examples,'customer_message':case['text']},ensure_ascii=False)}]
    checks['exact_intents_and_prompts'] &= (len(examples)==3 and all(e in selected_training for e in examples) and intent['prompt']==expected_messages and intent['examples_sha256']==digest(examples) and row['input_sha256']==intent['input_sha256']==case['input_sha256'])
    start,end=(datetime.fromisoformat(x) for x in (intent['started_at'],row['finished_at']))
    checks['timestamps_and_identity'] &= (datetime.fromisoformat(p['created_at'])<=start<=end<datetime.fromisoformat(p['expires_at']))
    if model['status']=='completed':
        body={'model':p['profile']['model'],'temperature':0,'seed':0,'stream':False,'max_tokens':p['profile']['max_tokens'],'messages':expected_messages,'response_format':{'type':'json_schema','json_schema':{'name':'support_routing','strict':True,'schema':{'type':'object','additionalProperties':False,'required':['queue'],'properties':{'queue':{'type':'string','enum':list(protocol['labels'])+['review']}}}}}}
        checks['exact_intents_and_prompts'] &= model['prompt']==expected_messages and digest(body)==model['request_sha256']
        u=model['usage'];checks['timestamps_and_identity'] &= (model['reported_model']==p['profile']['model'] and model['reported_system_fingerprint']==p['profile']['system_fingerprint'] and u['total_tokens']==u['prompt_tokens']+u['completion_tokens'] and u['completion_tokens']<=128)

def model_good(r):return r['model']['status']=='completed' and r['model']['queue']==refs[r['case_id']] and 0<r['latency_ms']<=30000
correct=sum(model_good(r) for r in rows);comparisons={};confusion={};disagreements={}
for name in protocol['baselines']:
    good=lambda r:r['baselines'][name]['queue']==refs[r['case_id']]
    wins=sum(model_good(r) and not good(r) for r in rows);losses=sum(good(r) and not model_good(r) for r in rows);n=wins+losses
    pv=sum(math.comb(n,k) for k in range(wins,n+1))/(2**n) if n else 1.0
    comparisons[name]={'correct':sum(good(r) for r in rows),'model_only_correct':wins,'baseline_only_correct':losses,'net_correct_gain':wins-losses,'one_sided_p':pv}
    checks['score_'+name]=all(score['comparisons'][name][k]==v for k,v in comparisons[name].items())
    disagreements[name]={'model_only_correct':[r['case_id'] for r in rows if model_good(r) and not good(r)],'baseline_only_correct':[r['case_id'] for r in rows if good(r) and not model_good(r)]}
for arm in ['model']+protocol['baselines']:
    counts=collections.Counter((refs[r['case_id']],r['model'].get('queue','error') if arm=='model' else r['baselines'][arm]['queue']) for r in rows)
    confusion[arm]=[{'expected':e,'proposed':o,'count':n} for (e,o),n in sorted(counts.items())]
checks['model_correct']=correct==score['model_correct']
checks['all_receipts_present']=set(summary['artifact_sha256'])=={x.name for x in obs.iterdir() if x.is_file() and x.name!='summary.json'}
p95=lambda xs:sorted(xs)[math.ceil(.95*len(xs))-1]
resources={'baseline_fit_ms':summary['baseline_fit_ms'],'model_workflow_p95_ms':p95([r['latency_ms'] for r in rows]),'baseline_p95_ms':{name:p95([r['baselines'][name]['latency_ns']/1e6 for r in rows]) for name in protocol['baselines']},'tokens':{key:sum(r['model'].get('usage',{}).get(key,0) for r in rows) for key in ('prompt_tokens','completion_tokens','total_tokens')},'resource_limitations':'Baseline runs locally, model remotely. Equal hardware, provider utilization, monetary cost and reviewer effort are not measured.'}
assert all(checks.values()), {k:v for k,v in checks.items() if not v}
result={'schema_version':'support-routing-audit/v1','audited_at':datetime.now(timezone.utc).isoformat(),'all_checks_passed':True,'checks':checks,'model_correct':correct,'comparisons':comparisons,'confusion':confusion,'disagreements':disagreements,'resources':resources,'source_script_sha256':sha(Path(__file__)),'inference_calls':0,'workload_actions':0,'production_qualified':False,'boundary':'Independent offline recomputation from locally retained evidence; no independent provider attestation or fresh production confirmation.'}
with args.output.open('x') as f:json.dump(result,f,indent=2);f.write('\n')
print(json.dumps({'all_checks_passed':True,'checks':len(checks),'resources':resources},indent=2))
