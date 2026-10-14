"""Read-only pilot contract. Mechanical validation is not independent quality review."""
import hashlib
import json
import re
from datetime import datetime, timezone

FIELDS={'observed_at','site','scope','checks'}
OUTPUT={'snapshot_sha256','evidence_citations','confirmed_blockers','unknowns','recommended_next_action','human_review_required'}

def prepare(snapshot, now=None):
    if set(snapshot)!=FIELDS or snapshot['site'] not in ('oberon','flightpath'):
        raise ValueError('input outside sanitized snapshot contract')
    if snapshot['scope']!='synthetic-workload-smoke':
        raise ValueError('unqualified input scope')
    instant=datetime.fromisoformat(snapshot['observed_at'])
    age=((now or datetime.now(timezone.utc))-instant).total_seconds()
    if not 0<=age<=3600:raise ValueError('stale or future input: UNKNOWN')
    checks=snapshot['checks']
    if not isinstance(checks,dict) or not checks:raise ValueError('missing evidence: UNKNOWN')
    for name,value in checks.items():
        if not re.fullmatch(r'[a-z][a-z0-9_]{0,63}',name) or any(x in name for x in ('secret','token','credential','password','api_key')):
            raise ValueError('disallowed evidence field')
        if value is not None and type(value) is not bool:raise ValueError('only boolean or UNKNOWN evidence permitted')
    wire=json.dumps(snapshot,sort_keys=True,separators=(',',':'))
    return wire,hashlib.sha256(wire.encode()).hexdigest()

def validate(snapshot, output):
    _,digest=prepare(snapshot)
    checks=snapshot['checks'];errors=[]
    if not isinstance(output,dict) or set(output)!=OUTPUT:return {'color':'RED','errors':['output contract mismatch'],'scope':'mechanical-workload-smoke'}
    if output['snapshot_sha256']!=digest:errors.append('snapshot binding mismatch')
    if output['human_review_required'] is not True:errors.append('human review omitted')
    for key in ('evidence_citations','confirmed_blockers','unknowns'):
        if not isinstance(output[key],list) or any(not isinstance(x,str) for x in output[key]):errors.append('invalid '+key)
    if errors:return {'color':'RED','errors':errors,'scope':'mechanical-workload-smoke'}
    expected={k for k,v in checks.items() if v is False};unknown={k for k,v in checks.items() if v is None}
    if set(output['confirmed_blockers'])!=expected:errors.append('blocker mismatch')
    if set(output['unknowns'])!=unknown:errors.append('unknown evidence mismatch')
    citations=set(output['evidence_citations'])
    if any(c not in {'checks.'+k for k in checks} for c in citations):errors.append('unsupported citation')
    if not {'checks.'+k for k in expected|unknown}<=citations:errors.append('missing blocker or unknown citation')
    if not isinstance(output['recommended_next_action'],str) or not output['recommended_next_action'].strip():errors.append('recommendation absent')
    return {'color':'RED' if errors else 'GREEN','errors':errors,'scope':'mechanical-workload-smoke','independent_quality_review':'not_run','execution_authority':False}

def request_body(snapshot, model):
    prepare(snapshot)
    return {'model':model,'temperature':0,'max_tokens':128,'messages':[
        {'role':'user','content':'Evidence: '+json.dumps(snapshot['checks'],separators=(',',':'))+'. Read each check: false is a blocker, true passes, null is unknown. Return JSON with confirmed_blockers as an array of false check names, unknowns as an array of null check names, and recommended_next_action as a string for human review. Example: evidence {disk:false,network:null} gives confirmed_blockers [disk] and unknowns [network].'}]}

def bind_output(snapshot, model_output):
    """Bind model assertions without changing its blocker/unknown conclusions."""
    _,digest=prepare(snapshot)
    keys={'confirmed_blockers','unknowns','recommended_next_action'}
    if not isinstance(model_output,dict) or set(model_output)!=keys:raise ValueError('model output contract mismatch')
    for k in ('confirmed_blockers','unknowns'):
        if not isinstance(model_output[k],list) or any(not isinstance(x,str) for x in model_output[k]):raise ValueError('invalid model assertion')
    return dict(model_output,snapshot_sha256=digest,evidence_citations=['checks.'+k for k in model_output['confirmed_blockers']+model_output['unknowns']],human_review_required=True)
