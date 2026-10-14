"""Explicit-endpoint runner: reference labels first, anonymous grading afterward.

No default provider, tools, retries or cluster mutations. Bearer credentials are
read from an environment variable and are never included in saved provenance.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
from datetime import datetime, timezone
from urllib.parse import urlparse
from urllib.request import Request, urlopen
from operational_eval import freeze_digest, validate_labels
from model_judge import build_reference_request, build_grading_request, quality_verdict

def now():return datetime.now(timezone.utc).isoformat()
def digest_bytes(value):return hashlib.sha256(value).hexdigest()
def read(path):return json.loads(Path(path).read_text())
def write(path,value):Path(path).write_text(json.dumps(value,indent=2)+'\n')

def check_config(config):
    required=('endpoint','model','model_revision','candidate_model','token_env','approved_data_destination')
    if any(not isinstance(config.get(k),str) or not config[k].strip() for k in required):raise ValueError('judge endpoint/model/revision and approved data destination must be configured')
    if config['model']==config['candidate_model']:raise ValueError('self-judging prohibited')
    parsed=urlparse(config['endpoint'])
    if parsed.scheme!='https' or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment:raise ValueError('credential-free HTTPS base endpoint required')
    if config['approved_data_destination']!=parsed.hostname:raise ValueError('endpoint not bound to approved destination')
    if not config['token_env'].replace('_','').isalnum():raise ValueError('invalid token environment variable')

def prepare_transport_request(config, request):
    """Prepare a fresh call without adding conversation state or tools."""
    profile=config.get('api_profile','openai_compatible')
    result=json.loads(json.dumps(request))
    if profile=='openai_frontier':
        allowed={'model','messages','response_format','temperature','max_tokens'}
        if set(result)-allowed:raise ValueError('unexpected context or tools in frontier request')
        if len(result.get('messages',[]))!=2 or [m.get('role') for m in result['messages']]!=['system','user']:raise ValueError('fresh two-message judge request required')
        result.pop('temperature',None);result.pop('max_tokens',None)
        cap=config.get('reasoning_and_output_token_cap',8192)
        if not isinstance(cap,int) or isinstance(cap,bool) or not 1536<=cap<=8192:raise ValueError('frontier reasoning/output cap must be 1536–8192')
        effort=config.get('reasoning_effort','high')
        if effort not in ('low','medium','high'):raise ValueError('unsupported judge reasoning effort')
        result.update({'reasoning_effort':effort,'max_completion_tokens':cap,'store':False})
    elif profile!='openai_compatible':raise ValueError('unknown API profile')
    return result

class NoRedirect(__import__('urllib.request',fromlist=['HTTPRedirectHandler']).HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        raise ValueError('redirect prohibited: credentials must remain at the approved endpoint')

def call(config,request):
    from urllib.request import build_opener, HTTPSHandler
    from urllib.error import HTTPError, URLError
    import ssl
    check_config(config)
    token=os.environ.get(config['token_env'])
    if not token:raise ValueError('judge bearer credential environment variable is unset')
    context=ssl.create_default_context(cafile=config.get('ca_file') or None)
    request=prepare_transport_request(config,request)
    body=json.dumps(request,separators=(',',':')).encode()
    req=Request(config['endpoint'].rstrip('/')+'/chat/completions',data=body,
        headers={'Content-Type':'application/json','Authorization':'Bearer '+token},method='POST')
    started=now()
    try:
        with build_opener(NoRedirect(),HTTPSHandler(context=context)).open(req,timeout=180) as response:raw=response.read(1024*1024+1)
    except HTTPError as e:raise ValueError('judge HTTP failure '+str(e.code)) from None
    except URLError:raise ValueError('judge connection or TLS failure') from None
    if len(raw)>1024*1024:raise ValueError('judge response too large')
    envelope=json.loads(raw)
    if envelope.get('model')!=config['model']:raise ValueError('response model differs from configured judge; verify any aliases explicitly')
    choices=envelope.get('choices',[])
    if len(choices)!=1 or choices[0].get('finish_reason')!='stop':raise ValueError('judge response missing or truncated')
    result=json.loads(choices[0]['message']['content'])
    usage=envelope.get('usage',{})
    if not isinstance(usage,dict):raise ValueError('invalid usage metadata')
    provenance={'model':config['model'],'model_revision':config['model_revision'],'endpoint':config['endpoint'],
        'prompt_sha256':digest_bytes(body),'response_sha256':digest_bytes(raw),'generated_at':now(),
        'started_at':started,'context_policy':'fresh snapshot and rubric only; no chat history or tools','api_profile':config.get('api_profile','openai_compatible'),'usage':{k:v for k,v in usage.items() if k in ('prompt_tokens','completion_tokens','total_tokens') and isinstance(v,int)}}
    return result,provenance

def candidate_rows(packet,artifact,reference):
    if artifact.get('corpus_sha256')!=packet['corpus_sha256']:raise ValueError('candidate corpus mismatch')
    if artifact.get('reference_sha256')!=freeze_digest(reference):raise ValueError('candidate not bound to frozen reference')
    if artifact.get('model')!=reference['candidate_model']:raise ValueError('candidate model mismatch')
    frozen=datetime.fromisoformat(reference['provenance']['frozen_at'].replace('Z','+00:00'))
    rows=artifact.get('answers',[]); ids=[r.get('case_id') for r in rows]
    if len(ids)!=len(set(ids)) or set(ids)!=set(packet['case_ids']):raise ValueError('complete unique candidate answers required')
    cases={c['case_id']:c for c in packet['corpus']['cases']}
    for row in rows:
        stamp=datetime.fromisoformat(row['started_at'].replace('Z','+00:00'))
        if stamp.tzinfo is None or stamp<=frozen:raise ValueError('candidate execution must follow reference freeze')
        answer=row['answer']
        if answer.get('assessment') not in ('normal','degraded','blocked','unknown'):raise ValueError('candidate assessment invalid')
        if not isinstance(answer.get('findings'),list) or not answer['findings']:raise ValueError('candidate findings missing')
        allowed={o['id'] for o in cases[row['case_id']]['observations']}
        for finding in answer['findings']:
            ids=finding.get('evidence_ids')
            if not isinstance(ids,list) or not ids or any(not isinstance(x,str) for x in ids) or not set(ids)<=allowed:raise ValueError('candidate citation invalid')
            if not isinstance(finding.get('summary'),str) or not finding['summary'].strip():raise ValueError('candidate finding summary missing')
        if not isinstance(answer.get('unknowns'),list) or any(not isinstance(x,str) for x in answer['unknowns']):raise ValueError('candidate unknowns invalid')
        if not isinstance(answer.get('recommended_next_action'),str) or not answer['recommended_next_action'].strip():raise ValueError('candidate action missing')
    return {r['case_id']:r['answer'] for r in rows}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase',choices=['reference','grade']);parser.add_argument('--config',required=True)
    parser.add_argument('--corpus',required=True);parser.add_argument('--output',required=True)
    parser.add_argument('--reference');parser.add_argument('--answers')
    args=parser.parse_args();config=read(args.config);check_config(config);packet=read(args.corpus)
    if freeze_digest(packet['corpus'])!=packet['corpus_sha256']:raise ValueError('corpus fingerprint invalid')
    if set(packet['case_ids']) & {'C01','C02','C03','C04'}:raise ValueError('development calibration cases prohibited from this held-out runner')
    if len(packet['case_ids'])<12:raise ValueError('at least 12 held-out cases required')
    if Path(args.output).exists():raise ValueError('output already exists; frozen records cannot be overwritten')
    if args.phase=='reference':
        labels=[];records=[]
        for case in packet['corpus']['cases']:
            row,record=call(config,build_reference_request(case,config['model']))
            if row.get('case_id')!=case['case_id']:raise ValueError('judge returned foreign reference case')
            labels.append(row);records.append(record)
            partial={'reviewer_kind':'model','candidate_model':config['candidate_model'],'labels':labels,'calls':records,'corpus_sha256':packet['corpus_sha256']}
            write(str(args.output)+'.partial.json',partial)
        provenance={'model':config['model'],'model_revision':config['model_revision'],'endpoint':config['endpoint'],
            'prompt_sha256':freeze_digest([r['prompt_sha256'] for r in records]),'response_sha256':freeze_digest([r['response_sha256'] for r in records]),
            'generated_at':records[-1]['generated_at'],'frozen_at':now()}
        result={'reviewer_kind':'model','candidate_model':config['candidate_model'],'corpus_sha256':packet['corpus_sha256'],'provenance':provenance,'labels':labels,'calls':records}
        validate_labels(packet,result);write(args.output,result)
    else:
        if not args.reference or not args.answers:raise ValueError('reference and candidate answers required')
        reference=read(args.reference);validate_labels(packet,reference)
        if reference['provenance']['model']!=config['model'] or reference['provenance']['model_revision']!=config['model_revision']:raise ValueError('judge identity must match frozen reference for this arm')
        answers=candidate_rows(packet,read(args.answers),reference)
        refs={r['case_id']:r for r in reference['labels']};grades=[];records=[]
        for case in packet['corpus']['cases']:
            row,record=call(config,build_grading_request(case,refs[case['case_id']],answers[case['case_id']],config['model']))
            if row.get('case_id')!=case['case_id']:raise ValueError('judge returned foreign grading case')
            grades.append(row);records.append(record)
            quality_verdict(packet,reference,grades)
            write(str(args.output)+'.partial.json',{'grades':grades,'calls':records})
        result={'corpus_sha256':packet['corpus_sha256'],'reference_sha256':freeze_digest(reference),'grades':grades,'calls':records,
            'verdict':quality_verdict(packet,reference,grades),'finished_at':now()}
        write(args.output,result)
    print(json.dumps({'phase':args.phase,'cases':len(packet['case_ids']),'saved':args.output,'reference_sha256':freeze_digest(result) if args.phase=='reference' else result['reference_sha256']}))

if __name__=='__main__':
    try:main()
    except (ValueError,KeyError,TypeError) as e:raise SystemExit('Evaluation stopped: '+str(e))
