"""Single literal renewal fact; unchanged checker and bounded worker contract."""
import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import time

import clause_context_experiment_v9 as previous
import clause_transport_observation_v1 as observer

PROCEDURE='public-clause-single-literal-fact-v12+composition-v7'
validate_profile=previous.validate_profile
checker=previous.checker
proxy=previous.proxy
require=previous.require
IDENTITY_SCOPE=previous.IDENTITY_SCOPE


def build_messages(data):
    require(isinstance(data,dict) and set(data)=={'category','excerpt'},'Only category and excerpt are admitted')
    messages=previous.build_messages(data,'treatment')
    if data['category']=='Notice Period To Terminate Renewal':
        messages[0]['content']+=(
            ' For renewal notice, fact must contain exactly ONE contiguous literal notice amount WITH its '
            'time unit, copied from the evidence quotation. If multiple alternative notice periods each '
            'independently support the matching renewal provision, choose the first supported period in '
            'excerpt order and return only that literal amount-and-unit span as fact. Keep the qualifying '
            'notice context in evidence. Do not combine periods with semicolons or slashes, list alternative '
            'values, summarize conditions, or rewrite written numbers in fact. Classification needs one '
            'independently supporting fact, not extraction of every service-specific period. This formatting '
            'rule never supplies a missing unit, resolves ambiguous timing or a missing antecedent, or '
            'permits borrowing payment, cure or renewal-term durations. Preserve the existing relevance '
            'and needs_review rules and require the visible context to support the selected fact.')
    return messages


def validate_result(data,profile,result):
    require(isinstance(result,dict) and result.get('procedure_revision')==PROCEDURE,'New procedure identity required')
    projected=dict(result,procedure_revision=previous.PROCEDURES['treatment'])
    previous.validate_result(data,profile,'treatment',projected)


def validate_response(response,data,profile,elapsed):
    # Reuse every existing transport/trace check, then identify the actual caller.
    result=observer.validate_response(response,data,profile,'treatment',elapsed)
    result['procedure_revision']=PROCEDURE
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
        rows=observer.events_from(stdout)
        original=None
        if rows and isinstance(rows[-1],dict) and rows[-1].get('event')=='result':
            original=rows[-1]['result'];validate_result(data,profile,original)
            projected=copy.deepcopy(rows)
            projected[-1]['result']['procedure_revision']=previous.PROCEDURES['treatment']
            stdout=''.join(json.dumps(r)+'\n' for r in projected)
        decoded=observer.decode_worker(stdout,returncode,data,profile,'treatment')
        if decoded['outcome']=='completed':
            require(original is not None,'New procedure receipt missing');decoded['result']=original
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
