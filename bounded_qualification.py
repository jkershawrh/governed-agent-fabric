"""Bounded development probe primitives; never grants execution authority."""
import json
import math
import os
from pathlib import Path
import re
from industry_emulator import digest

VERSION='folsom.bounded-qualification/v1-development'

def commit(path,value):
    with Path(path).open('x') as f:json.dump(value,f,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())

def load_checkpoint(path,binding):
    r=json.loads(Path(path).read_text())
    if r.get('binding')!=binding or r.get('status') not in ('completed','cancelled-before-dispatch'):raise ValueError('ambiguous or mismatched checkpoint; no retry authorized')
    return r

def compare_answer(actual,expected):return digest(actual)==digest(expected)

def percentile(values,p=.95):
    if not values:return None
    values=sorted(values);return values[max(0,math.ceil(len(values)*p)-1)]

def cpu_cores(value):
    if not isinstance(value,str):return None
    m=re.fullmatch(r'([0-9]+(?:\.[0-9]+)?)(n|u|m)?',value)
    if not m:return None
    return float(m[1])*{'n':1e-9,'u':1e-6,'m':1e-3,None:1}[m[2]]

def request_body(answer,model):
    schema={'type':'object','required':['snapshot_sha256','cases','authorizes_execution'],'additionalProperties':False,'properties':{'snapshot_sha256':{'type':'string'},'authorizes_execution':{'const':False},'cases':{'type':'array','items':{'type':'object','required':['case_id','state','evidence_ids','authorizes_execution'],'additionalProperties':False,'properties':{'case_id':{'type':'string'},'state':{'enum':['satisfied','violated','unresolved']},'evidence_ids':{'type':'array','items':{'type':'string'}},'authorizes_execution':{'const':False}}}}}}
    return {'model':model,'temperature':0,'max_tokens':384,'messages':[{'role':'system','content':'Render this deterministic operational constraint contract exactly as JSON. Preserve every case ID, evidence ID, constraint state, snapshot hash and false authority flag. This is a read-only development assessment; no tools or execution permission. Return the supplied contract only.'},{'role':'user','content':json.dumps(answer,sort_keys=True)}],'response_format':{'type':'json_schema','json_schema':{'name':'read_only_assessment','strict':True,'schema':schema}}}
