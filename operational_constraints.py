"""Scoped classification of trusted collector receipts, never an authority grant.

Receipt flags are trusted collector assertions. Digests detect accidental/tampered
payloads against their recorded digest; they do not authenticate a malicious
producer. TLS verification occurs in the collector, not in this pure evaluator.
"""
from copy import deepcopy
from datetime import datetime
import re
from industry_emulator import digest
from evidence_preparation import quantity

VERSION='folsom.operational-constraints/v1-development'
NAMESPACE='folsom-model-eval'

def seal(receipt):
    r=deepcopy(receipt);r.pop('payload_sha256',None);r['payload_sha256']=digest(r);return r

def classify(receipt,rule,now,max_age_seconds=300):
    result={'class':rule.get('class'),'state':'unresolved','evidence_ids':[receipt.get('id')],'procedure_revision':VERSION,'authorizes_execution':False}
    def done(state,reason,**extra):return {**result,'state':state,'reason':reason,**extra}
    if receipt!=seal(receipt):return done('unresolved','receipt integrity mismatch')
    if receipt.get('namespace')!=NAMESPACE or receipt.get('tls_verified') is not True or not receipt.get('collector_identity'):return done('unresolved','unapproved namespace or collector transport assertion')
    try:
        a=datetime.fromisoformat(receipt['observed_at'].replace('Z','+00:00'));b=datetime.fromisoformat(now.replace('Z','+00:00'))
        if a.tzinfo is None or b.tzinfo is None or type(max_age_seconds) not in (int,float) or not 0<max_age_seconds<=3600:raise ValueError()
        age=(b-a).total_seconds()
        if not 0<=age<=max_age_seconds:return done('unresolved','stale or future-dated observation')
    except (ValueError,KeyError,TypeError,AttributeError):return done('unresolved','invalid freshness envelope')
    d=receipt.get('data',{});kind=rule.get('class')
    if kind=='quota':
        increment=rule.get('increment');rows=[]
        if d.get('kind')!='ResourceQuota' or not isinstance(increment,dict) or not increment:return done('unresolved','quota request or observation missing')
        for name,value in increment.items():
            h=quantity(d.get('hard',{}).get(name),name);u=quantity(d.get('used',{}).get(name),name);v=quantity(value,name)
            if not h or not u or not v or h[1]!=u[1] or h[1]!=v[1]:return done('unresolved','unsupported quota quantity or missing dimension')
            rows.append({'resource':name,'remaining':str(h[0]-u[0]),'increment':str(v[0]),'unit':h[1],'fits':v[0]<=h[0]-u[0]})
        return done('satisfied' if all(r['fits'] for r in rows) else 'violated','declared incremental quota constraint only; admission and scheduling unproven',dimensions=rows)
    if kind=='readiness':
        values=[d.get(k) for k in ('generation','observed_generation','available_replicas')];minimum=rule.get('minimum_available')
        if d.get('kind')!='Deployment' or any(type(v) is not int or v<0 for v in values) or type(minimum) is not int or minimum<1:return done('unresolved','readiness observation incomplete')
        if values[1]!=values[0]:return done('unresolved','controller has not observed the exact generation')
        return done('satisfied' if values[2]>=minimum else 'violated','reported availability only; inference quality and latency unproven')
    if kind=='runtime-image':
        expected=rule.get('expected_image')
        if d.get('kind')!='Pod' or not isinstance(expected,str) or not re.fullmatch(r'.+@sha256:[a-f0-9]{64}',expected) or not d.get('image_ids'):return done('unresolved','pinned image observation missing')
        return done('satisfied' if all(x==expected for x in d['image_ids']) else 'violated','observed runtime-image digest match only; weight identity unproven')
    if kind=='permission':
        if d.get('kind')!='PermissionReview' or any(d.get(k)!=rule.get(k) or not rule.get(k) for k in ('subject','verb','resource','namespace')) or type(d.get('allowed')) is not bool:return done('unresolved','permission observation does not bind the exact subject, action and target')
        return done('satisfied' if d['allowed'] else 'violated','Kubernetes permission review only; no grant, MaaS permission or business-action authority')
    return done('unresolved','required class has no registered measured observation evaluator')
