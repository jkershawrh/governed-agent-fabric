"""Read-only bounded qualification runner. Real calls have no automatic retry."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import threading
import time
import re
from bounded_qualification import commit,load_checkpoint,request_body,compare_answer,cpu_cores
from industry_emulator import digest
from operational_observer import collect
from operational_constraints import classify
from maas_live import Lease,validate_profile
from qualification_transport import request

ROOT=Path(__file__).resolve().parent
SOURCE_FILES=['qualification_runner.py','bounded_qualification.py','qualification_transport.py','operational_observer.py','operational_constraints.py','industry_emulator.py','evidence_preparation.py','maas_live.py']
def source_hashes():return {n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in SOURCE_FILES}
def now():return datetime.now(timezone.utc).isoformat()
def prefix():return ['oc','--kubeconfig='+os.environ['FOLSOM_KUBECONFIG'],'--insecure-skip-tls-verify=false','--certificate-authority='+os.environ['FOLSOM_API_CA_FILE'],'--request-timeout=20s']
def checked(args,input=None):
 r=subprocess.run(prefix()+args,input=input,capture_output=True,text=True,timeout=45)
 if r.returncode:raise ValueError('scoped observation failed')
 return r.stdout

def telemetry(profile):
 sample={'observed_at':now()}
 try:
  m=json.loads(checked(['get','--raw','/apis/metrics.k8s.io/v1beta1/namespaces/folsom-model-eval/pods/'+profile['pod']]))
  sample['resource_metrics']={'timestamp':m['timestamp'],'window':m['window'],'containers':[{'name':c['name'],'cpu':c['usage'].get('cpu'),'memory':c['usage'].get('memory'),'cpu_cores':cpu_cores(c['usage'].get('cpu'))} for c in m['containers']]}
 except Exception:sample['resource_metrics']={'unavailable':True}
 names=['vllm:num_requests_running','vllm:num_requests_waiting','vllm:e2e_request_latency_seconds_count','vllm:e2e_request_latency_seconds_sum','vllm:request_queue_time_seconds_count','vllm:request_queue_time_seconds_sum','vllm:time_to_first_token_seconds_count','vllm:time_to_first_token_seconds_sum']
 code="import urllib.request; s=urllib.request.urlopen('http://127.0.0.1:8080/metrics',timeout=5).read().decode(); print('\\n'.join(l for l in s.splitlines() if not l.startswith('#') and any(l.startswith(p) for p in "+repr(names)+")))"
 try:
  raw=checked(['exec','pod/'+profile['pod'],'-n','folsom-model-eval','-c','model-server','--','python','-c',code]);sample['native']={}
  for line in raw.splitlines():
   k,v=line.rsplit(' ',1);sample['native'][k]=float(v)
 except Exception:sample['native']={'unavailable':True}
 return sample

def preparation(protocol):
 p=protocol['profile'];start=time.monotonic();obs=collect(os.environ['FOLSOM_KUBECONFIG'],os.environ['FOLSOM_API_CA_FILE'],p);t=now();kinds={x['data']['kind']:x for x in obs['receipts']};rows=[]
 for c in protocol['cases']:
  a=classify(kinds[c['receipt_kind']],c['rule'],t,300);rows.append({'case_id':c['id'],'state':a['state'],'evidence_ids':a['evidence_ids'],'authorizes_execution':False})
 answer={'snapshot_sha256':digest(obs),'cases':rows,'authorizes_execution':False};elapsed=time.monotonic()-start;body=request_body(answer,p['request_model'])
 code="import json,sys; from transformers import AutoTokenizer; t=AutoTokenizer.from_pretrained('/models/granite8b',local_files_only=True); print(len(t.apply_chat_template(json.load(sys.stdin),tokenize=True,add_generation_prompt=True)))"
 tokens=int(checked(['exec','-i','pod/'+p['pod'],'-n','folsom-model-eval','-c','model-server','--','python','-c',code],json.dumps(body['messages'])).strip())
 if tokens>protocol['budgets']['prompt_tokens'] or tokens+384>2048:raise ValueError('context or frozen token-rate budget exceeded')
 return obs,answer,body,tokens,elapsed

def stage(protocol,directory,name,identity,prepared=None):
 binding=digest({'protocol':protocol,'stage':name});result_path=directory/(name+'.result.json');intent_path=directory/(name+'.intent.json')
 if result_path.exists():return load_checkpoint(result_path,binding)
 if intent_path.exists():raise ValueError('ambiguous stage intent; no retry authorized')
 commit(intent_path,{'binding':binding,'status':'intent-recorded','observed_at':now()});started=time.monotonic();lease=None
 row={'stage':name,'binding':binding,'started_at':now(),'automatic_retries':0,'model_calls_attempted':0,'authorizes_execution':False}
 try:
  obs,answer,body,tokens,prep_elapsed=prepared or preparation(protocol);row.update(observation=obs,baseline_answer=answer,baseline_compute_with_collection_seconds=prep_elapsed,prompt_tokens_preflight=tokens)
  lease=Lease(protocol['profile'],request,identity);row['key_name']=lease.name;lease.acquire();row.update(key_id=lease.id,key_name=lease.name,owner_subscription_bound=True,model_calls_attempted=1)
  t=time.monotonic();status,data=request('POST',protocol['profile']['request_path'],lease.key,body,protocol['profile']['gateway_model_name'],timeout=120);row['http_elapsed_seconds']=time.monotonic()-t;row['http_status']=status
  if status!=200:raise ValueError('inference returned non-success')
  row['reported_model']=data.get('model');row['usage']=data.get('usage',{});row['finish_reason']=data['choices'][0].get('finish_reason');row['output']=json.loads(data['choices'][0]['message']['content'])
  row['quality_correct']=compare_answer(row['output'],answer);row['identity_matches']=row['reported_model']==protocol['profile']['served_model'];row['tokenizer_matches']=row['usage'].get('prompt_tokens')==tokens;row['not_truncated']=row['finish_reason']=='stop';row['status']='completed'
 except Exception as e:row.update(status='failed',error_type=type(e).__name__)
 finally:
  if lease:
   try:row['key_revoked_readback']=lease.close()
   except Exception:row['key_revoked_readback']=False
  row['stage_elapsed_seconds']=time.monotonic()-started;row['deadline_met']=row['stage_elapsed_seconds']<=protocol['budgets']['stage_seconds'];row['finished_at']=now();commit(result_path,row)
 print('QUALIFICATION_STAGE='+json.dumps({k:row.get(k) for k in ['stage','status','quality_correct','http_status','http_elapsed_seconds','key_revoked_readback']}),flush=True);return row

def audit(protocol,directory):
 if protocol['source_sha256_by_file']!=source_hashes():raise ValueError('frozen source mismatch')
 stages=[f'T{t}-S{s}' for t in range(1,4) for s in range(1,3)]+['Q1','Q2'];loaded=[load_checkpoint(directory/(n+'.result.json'),digest({'protocol':protocol,'stage':n})) for n in stages]
 return {'observed_at':now(),'completed_checkpoints_reused':len(loaded),'new_model_calls':0,'scope':'actual process restart reading completed stage checkpoints; no network dispatch','authorizes_execution':False}

def run(protocol,directory):
 validate_profile(protocol['profile'])
 if protocol['source_sha256_by_file']!=source_hashes():raise ValueError('frozen source mismatch')
 directory.mkdir(parents=True,exist_ok=True);identity=Path(os.environ['FOLSOM_CLIENT_TOKEN_FILE']).read_text().strip();telemetry_rows=[];stop=threading.Event()
 def sampler():
  while not stop.is_set():
   telemetry_rows.append(telemetry(protocol['profile']));stop.wait(6)
 thread=threading.Thread(target=sampler);thread.start();rows=[];trajectories=[];last=0
 try:
  for trial in range(1,4):
   start=time.monotonic();trial_rows=[]
   for step in range(1,3):
    time.sleep(max(0,65-(time.monotonic()-last)));last=time.monotonic();r=stage(protocol,directory,f'T{trial}-S{step}',identity);rows.append(r);trial_rows.append(r)
    if r['status']!='completed':break
   trajectories.append({'trial':trial,'elapsed_seconds':time.monotonic()-start,'steps_completed':sum(r['status']=='completed' for r in trial_rows),'minimum_span_met':time.monotonic()-start>=protocol['budgets']['minimum_trajectory_seconds']})
  time.sleep(max(0,65-(time.monotonic()-last)))
  prepared=[preparation(protocol),preparation(protocol)]
  if sum(p[3]+384 for p in prepared)>2048:raise ValueError('paired token-rate bound exceeded')
  paired_before=telemetry(protocol['profile'])
  with ThreadPoolExecutor(max_workers=2) as pool:rows.extend(list(pool.map(lambda x:stage(protocol,directory,'Q'+str(x+1),identity,prepared[x]),range(2))))
  paired_after=telemetry(protocol['profile'])
 finally:stop.set();thread.join(timeout=100)
 telemetry_rows.append(telemetry(protocol['profile']));report={'observed_at':now(),'protocol_sha256':digest(protocol),'source_sha256_by_file':source_hashes(),'stages':rows,'trajectories':trajectories,'telemetry':telemetry_rows,'paired_native_before':paired_before,'paired_native_after':paired_after,'automatic_retries':0,'authorizes_execution':False};commit(directory/'report.json',report);return report

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('mode',choices=['run','audit','cancel','audit-stage']);p.add_argument('--protocol',required=True,type=Path);p.add_argument('--directory',required=True,type=Path);p.add_argument('--stage',default='cancel-before-dispatch');a=p.parse_args();protocol=json.loads(a.protocol.read_text());
 if a.mode=='cancel':
  if protocol['source_sha256_by_file']!=source_hashes():raise ValueError('frozen source mismatch')
  a.directory.mkdir(parents=True,exist_ok=True)
  if (a.directory/(a.stage+'.intent.json')).exists():raise ValueError('dispatch may have occurred; cannot claim pre-dispatch cancellation')
  result={'binding':digest({'protocol':protocol,'stage':a.stage}),'status':'cancelled-before-dispatch','model_calls':0,'key_acquisitions':0,'authorizes_execution':False};commit(a.directory/(a.stage+'.result.json'),result)
 elif a.mode=='audit-stage':result=load_checkpoint(a.directory/(a.stage+'.result.json'),digest({'protocol':protocol,'stage':a.stage}))
 else:result=run(protocol,a.directory) if a.mode=='run' else audit(protocol,a.directory)
 print('QUALIFICATION_REPORT='+json.dumps(result if a.mode!='run' else {'stages':len(result['stages']),'trajectories':result['trajectories']}),flush=True)
