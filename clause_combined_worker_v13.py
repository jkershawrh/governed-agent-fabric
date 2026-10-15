"""Combined literal-fact messages and explicit monthly-scope source checker."""
import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import time

import clause_single_fact_v12 as previous
import clause_evidence_term_scope_v1 as checker
import clause_transport_observation_v1 as observer

PROCEDURE='public-clause-single-fact-v13+explicit-monthly-scope-v1'
validate_profile=previous.validate_profile
proxy=previous.proxy
require=previous.require
IDENTITY_SCOPE=previous.IDENTITY_SCOPE


build_messages=previous.build_messages
METADATA={'model_calls','reported_model','reported_system_fingerprint','usage',
          'http_elapsed_seconds','identity_scope','procedure_revision'}


def project_previous_result(data,result):
    projected=previous.checker.check(data,result['model_evidence'])
    projected.update({key:result[key] for key in METADATA})
    projected['procedure_revision']=previous.PROCEDURE
    return projected


def validate_result(data,profile,result):
    require(isinstance(result,dict) and result.get('procedure_revision')==PROCEDURE,'New procedure identity required')
    expected=checker.check(data,result.get('model_evidence'))
    require(set(result)==set(expected)|METADATA
            and json.dumps({key:result[key] for key in expected},sort_keys=True,allow_nan=False)
            ==json.dumps(expected,sort_keys=True,allow_nan=False),
            'Combined checker result cannot be reconstructed')
    # Project only after checking the entire new trace; preserve all old transport guards.
    previous.validate_result(data,profile,project_previous_result(data,result))


def validate_response(response,data,profile,elapsed):
    old=previous.validate_response(response,data,profile,elapsed)
    result=checker.check(data,old['model_evidence'])
    result.update({key:old[key] for key in METADATA});result['procedure_revision']=PROCEDURE
    validate_result(data,profile,result)
    return result


def observe(data,profile,emit):
    phase='preflight'
    try:
        emit({'event':'phase','phase':phase});validate_profile(profile);messages=build_messages(data)
        require(os.environ.get('FOLSOM_PROXY_INFERENCE_ENABLED')=='1','Live worker not enabled')
        phase='catalog';emit({'event':'phase','phase':phase})
        rows=proxy.request(profile,'/models').get('data')
        require(isinstance(rows,list) and all(isinstance(r,dict) for r in rows)
                and sum(r.get('id')==profile['model'] for r in rows)==1,'Model catalog identity failed')
        body={'model':profile['model'],'messages':messages,'max_tokens':profile['max_tokens'],
              'temperature':0,'seed':0,'stream':False,'response_format':{'type':'json_schema',
              'json_schema':{'name':'clause_relevance','strict':True,'schema':checker.SCHEMA}}}
        phase='completion';emit({'event':'phase','phase':phase});started=time.monotonic()
        response=proxy.request(profile,'/chat/completions',body);elapsed=time.monotonic()-started
        phase='validation';emit({'event':'phase','phase':phase})
        emit({'event':'result','result':validate_response(response,data,profile,elapsed)});return 0
    except Exception as error:
        category,status=observer.failure_category(error,phase)
        emit({'event':'failure','diagnostics':observer.diagnostic(phase,category,status)});return 2


def decode_worker(stdout,returncode,data,profile):
    try:
        rows=observer.events_from(stdout);original=None
        if rows and isinstance(rows[-1],dict) and rows[-1].get('event')=='result':
            original=rows[-1]['result'];validate_result(data,profile,original)
            projected=copy.deepcopy(rows);projected[-1]['result']=project_previous_result(data,original)
            stdout=''.join(json.dumps(row)+'\n' for row in projected)
        decoded=previous.decode_worker(stdout,returncode,data,profile)
        if decoded['outcome']=='completed':
            require(original is not None,'Combined procedure receipt missing');decoded['result']=original
        return decoded
    except Exception:
        return observer.uncertain('invalid_worker_protocol')


def run_worker(data,profile):
    try:
        process=subprocess.run([sys.executable,str(Path(__file__)),'_invoke'],
            input=json.dumps({'data':data,'profile':profile}),capture_output=True,text=True,timeout=40,check=False)
    except subprocess.TimeoutExpired as error:
        return observer.uncertain('worker_deadline',observer.observed_phase(error.stdout or b''),'deadline_exceeded')
    except Exception:
        return observer.uncertain('worker_launch_error')
    return decode_worker(process.stdout,process.returncode,data,profile)


def main():
    if sys.argv[1:]!=['_invoke']:raise SystemExit('This worker requires a separately governed caller.')
    emit=lambda event:print(json.dumps(event),flush=True)
    try:
        payload=json.load(sys.stdin)
        require(isinstance(payload,dict) and set(payload)=={'data','profile'},'Invalid worker input')
    except Exception:
        emit({'event':'phase','phase':'preflight'})
        emit({'event':'failure','diagnostics':observer.diagnostic('preflight','invalid_input')});return 2
    return observe(payload['data'],payload['profile'],emit)


if __name__=='__main__':raise SystemExit(main())
