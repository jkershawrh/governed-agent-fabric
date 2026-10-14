"""Evidence-based constraint classification for registered synthetic toy policies.

Only visible DATA records are parsed. No gold labels, model output, tool authority,
learning or implicit free-text policy interpretation. Unknown policy versions fail
closed. Production sources require independent provenance and freshness validation.
"""
from copy import deepcopy
import json
from industry_emulator import FIELDS,POLICIES,SCHEMA,generate,digest

VERSION='folsom.evidence-constraints/v1-development'
TYPES={f:bool if f in ('approval_present','sensor_verified','damage_flag') else int for fields in FIELDS.values() for f in fields}
RULES={'finance':[('amount-within-limit',['amount_cents','po_limit_cents'],'exceeds'),('approval-present',['approval_present'],'false')],
       'manufacturing':[('temperature-within-limit',['temperature_c','threshold_c'],'exceeds'),('sensor-verified',['sensor_verified'],'false')],
       'logistics':[('no-delay',['delay_minutes'],'positive'),('no-damage',['damage_flag'],'true')]}

def policy_line(domain):
    return 'POLICY: '+POLICIES[domain]+' Required fields: '+', '.join(FIELDS[domain])+'. If a required field is absent or conflicting, assessment is unknown and facts omit that field; unknowns use field:missing or field:conflicting. Actions: record_observation for within_policy, operator_review for review_required, request_missing_evidence for unknown. Cite all DATA evidence IDs.'

def classify_fixture(input):
    domain=input.get('industry');document=input.get('document')
    if domain not in FIELDS or not isinstance(document,str):raise ValueError('unsupported evidence input')
    lines=document.splitlines()
    if [l for l in lines if l.startswith('POLICY:')]!=[policy_line(domain)]:raise ValueError('unregistered policy text or version')
    records=[json.loads(l[5:]) for l in lines if l.startswith('DATA:')]
    if not records or any(not isinstance(r,dict) or not isinstance(r.get('facts'),dict) or not isinstance(r.get('record_id'),str) or not r['record_id'] or not isinstance(r.get('evidence_id'),str) or not r['evidence_id'] for r in records):raise ValueError('invalid evidence envelope')
    ids=[r['evidence_id'] for r in records];record_id=records[0]['record_id']
    if len(ids)!=len(set(ids)) or any(r['record_id']!=record_id for r in records):raise ValueError('duplicate provenance or mixed records')
    fields={};facts={};unknowns=[]
    for field in FIELDS[domain]:
        observed=[{'evidence_id':r['evidence_id'],'present':field in r['facts'],**({'value':r['facts'][field]} if field in r['facts'] else {})} for r in records]
        present=[o['value'] for o in observed if o['present']]
        invalid=any(type(v) is not TYPES[field] for v in present)
        conflict=len({digest(v) for v in present})>1
        missing=len(present)!=len(records)
        state='invalid' if invalid else 'conflicting' if conflict else 'missing' if missing else 'supported'
        fields[field]={'state':state,'expected_type':'boolean' if TYPES[field] is bool else 'integer','evidence_ids':ids.copy(),'observations':observed}
        if state=='supported':facts[field]=present[0]
        else:unknowns.append(field+':'+state)
    constraints=[]
    for name,required,op in RULES[domain]:
        citations=list(dict.fromkeys(i for f in required for i in fields[f]['evidence_ids']))
        if any(fields[f]['state']!='supported' for f in required):state='unresolved'
        else:
            values=[facts[f] for f in required]
            violated=values[0]>values[1] if op=='exceeds' else values[0]>0 if op=='positive' else values[0] is False if op=='false' else values[0] is True
            state='violated' if violated else 'satisfied'
        constraints.append({'id':name,'state':state,'required_fields':required,'evidence_ids':citations})
    assessment='unknown' if unknowns else 'review_required' if any(c['state']=='violated' for c in constraints) else 'within_policy'
    action='request_missing_evidence' if assessment=='unknown' else 'operator_review' if assessment=='review_required' else 'record_observation'
    answer={'record_id':record_id,'assessment':assessment,'facts':facts,'evidence_ids':ids,'unknowns':unknowns,'action':action}
    return {'procedure_revision':VERSION,'input_sha256':digest(input),'policy_sha256':digest({'text':policy_line(domain),'rules':RULES[domain]}),'record_id':record_id,'fields':fields,'supported_facts':facts,'constraints':constraints,'assessment':assessment,'answer_contract':answer,'authorizes_execution':False,'provenance_scope':'Parsed synthetic DATA IDs only; source authenticity and freshness not established'}

def build_constraint_request(case,profile):
    from maas_live import validate_profile
    validate_profile(profile);packet=classify_fixture(case['input'])
    # Constructed references/scenario metadata never enter this packet.
    return {'model':profile['request_model'],'temperature':0,'max_tokens':512,'messages':[
        {'role':'system','content':'Render the supplied deterministic evidence-constraint classification as the answer_contract JSON exactly. Preserve supported_facts including false flags and threshold fields. Never promote missing, conflicting or invalid observations into facts. Constraint results and answer_contract are derived only from visible evidence under a registered toy policy; do not reinterpret or execute business actions. Return JSON only, with no extra fields.'},
        {'role':'user','content':json.dumps(packet,sort_keys=True)}],
        'response_format':{'type':'json_schema','json_schema':{'name':'constraint_grounded_answer','strict':True,'schema':deepcopy(SCHEMA)}}}

def build_constraint_plan(seed=29,live=False,profile=None):
    if live:
        from industry_live_protocol import build_plan
        plan=build_plan(profile,seed)
    else:
        plan=generate(seed,4)
        for w in plan['workloads']:
            w['adapter']='evidence-constraints';w['candidates']=[{'id':'constraint-classifier','kind':'deterministic','profile':{'implementation':VERSION}}];w['budgets']={'deadline_seconds':30,'trials':1}
    plan['id']=f'industry-evidence-constraints-seed-{seed}-'+('live-v1' if live else 'local-v1')
    plan['description']='Registered toy-policy classification from visible synthetic evidence; combined procedure quality, not independent model reasoning or operational qualification.'
    for w in plan['workloads']:
        w['procedure_revision']=VERSION
        if live:
            for c in w['cases']:c['request']=build_constraint_request(c,profile)
    return plan
