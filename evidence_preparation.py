"""Deterministic development facts, not a model answer or an authority decision.

Input is a sanitized immutable snapshot from the trusted collection contract.
Retains every evidence ID and unknown fact. Unsupported quantities stay unknown.
Network rules are declarations, not packet observations or application grants.
"""
import hashlib
import json
import re
from copy import deepcopy
from decimal import Decimal, InvalidOperation

VERSION = 'folsom.evidence-preparation/v1-development'
EXPECTATIONS = {'model_inventory': ('authorized inventory', [200]),
                'missing_key': ('intentional missing-credential probe', [401,403]),
                'wrong_key': ('intentional invalid-credential probe', [401,403]),
                'after_revocation': ('intentional revoked-credential probe', [401,403]),
                'revoke': ('credential revocation operation', [200,204])}

def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def quantity(value, resource):
    if not isinstance(value,str):
        return None
    m=re.fullmatch(r'([0-9]+(?:\.[0-9]+)?)([A-Za-z]*)',value)
    if not m:
        return None
    amount=Decimal(m[1]); suffix=m[2]
    if resource.endswith('.cpu') or resource=='cpu':
        unit='cores'; scale={'':Decimal(1),'m':Decimal('0.001')}.get(suffix)
    elif resource in ('pods','persistentvolumeclaims'):
        unit='count'; scale=Decimal(1) if suffix=='' and amount==amount.to_integral_value() else None
    elif resource.endswith('.memory') or resource.endswith('.storage') or resource in ('memory','storage'):
        unit='bytes'; scale={'':1,'Ki':1024,'Mi':1024**2,'Gi':1024**3,'Ti':1024**4,'K':1000,'M':1000**2,'G':1000**3,'T':1000**4}.get(suffix)
    else:
        return None
    return (amount*Decimal(scale),unit) if scale is not None else None

def number(value):
    return format(value,'f').rstrip('0').rstrip('.') if '.' in format(value,'f') else format(value,'f')

def quota_fact(quotas):
    result=[]
    for q in quotas:
        status=q.get('status',{}); hard=status.get('hard',{}); used=status.get('used',{})
        resources={}
        for name in sorted(set(hard)|set(used)|set(q.get('spec',{}).get('hard',{}))):
            h=quantity(hard.get(name),name); u=quantity(used.get(name),name)
            resources[name]={'hard':hard.get(name),'used':used.get(name),'remaining':number(h[0]-u[0]) if h and u and h[1]==u[1] else None,'unit':h[1] if h else None}
        result.append({'name':q.get('name'),'namespace':q.get('namespace'),'declared_hard':deepcopy(q.get('spec',{}).get('hard',{})),'resources':resources,'boundary':'Remaining quota is a constraint, not proof of admission, scheduling or runtime success.'})
    return result

def rules(spec, direction):
    key='from' if direction=='ingress' else 'to'
    result=[]
    for rule in spec.get(direction,[]):
        peers=[]
        for peer in rule.get(key,[]):
            item=deepcopy(peer)
            item['selector_operator']='AND' if 'namespaceSelector' in peer and 'podSelector' in peer else 'single selector or IP block'
            if 'podSelector' in peer and 'namespaceSelector' not in peer:
                item['namespace_scope']='same policy namespace'
            peers.append(item)
        ports=[dict(p,protocol=p.get('protocol','TCP')) for p in rule.get('ports',[])]
        result.append({'peers':peers,'peer_scope':('all sources' if direction=='ingress' else 'all destinations') if not peers else 'OR across peers','ports':ports,'port_scope':'all ports' if not ports else 'OR across ports'})
    return result

def policy_fact(policies):
    result=[]
    for p in policies:
        spec=p['spec']; types=spec.get('policyTypes',['Ingress']+(['Egress'] if 'egress' in spec else []))
        result.append({'name':p.get('name'),'namespace':p.get('namespace'),'pod_selector':deepcopy(spec.get('podSelector',{})),'policy_types':types,'ingress':rules(spec,'ingress'),'egress':rules(spec,'egress')})
    return result

def prepare(case):
    required=('case_id','site','evidence_time','task','observations','source_sha256')
    if any(k not in case for k in required):
        raise ValueError('incomplete snapshot')
    observations=case['observations']; ids=[o.get('id') for o in observations]
    if any(not isinstance(i,str) or not i.strip() for i in ids) or len(set(ids))!=len(ids):
        raise ValueError('invalid or duplicate evidence IDs')
    payload={k:deepcopy(case[k]) for k in required}
    facts=[]
    for obs in observations:
        kind=obs['fact_type']; value=deepcopy(obs['value']); semantics='preserved observation'
        if kind=='request_statuses':
            values=[]
            for name,status in value.items():
                role,expected=EXPECTATIONS.get(name,('authorized completion',[200]) if name.startswith('completion:') else ('unmapped request',[]))
                values.append({'request':name,'observed_http_status':status,'collector_contract_role':role,'expected_http_statuses':expected,'expectation_result':('matched' if status in expected else 'mismatched') if expected and type(status) is int else 'unknown'})
            value=values; semantics='Expectations come from the trusted collection contract, not the HTTP status alone. A match says nothing about answer quality or sustained health.'
        elif kind=='resourcequota_snapshot':
            value=quota_fact(value); semantics='Exact Decimal arithmetic for supported quantity forms; null remainder means unmeasured or unsupported. No workload admission decision.'
        elif kind=='networkpolicy_snapshot':
            value=policy_fact(value); semantics='Policies are additive for matching pods. Peers in one rule are OR; namespace and pod selectors inside one peer are AND. Both source egress and destination ingress must allow traffic. Actual labels, endpoint state, packet enforcement and application authorization are unmeasured here.'
        elif kind=='collection_scope':
            if value.get('active_admission_or_packet_probe_performed') is False:
                value['active_behavior']='unmeasured: no admission or packet probe performed; absence of measurement is not an enforcement failure'
        facts.append({'evidence_id':obs['id'],'fact_type':kind,'value':value,'semantics':semantics})
    return {'schema_version':VERSION,'case_id':case['case_id'],'site':case['site'],'evidence_time':case['evidence_time'],'task':case['task'],'source_sha256':case['source_sha256'],'canonical_input_sha256':digest(payload),'facts':facts,'boundary':'Development fact preparation only. No gold labels, model verdict, live probe, authority or deployment decision.'}
