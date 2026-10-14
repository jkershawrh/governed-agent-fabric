"""Frozen corpus and bounded reliability gates; neither supplies ground truth."""
import hashlib,json

def freeze_digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def validate_labels(packet, labels):
    kind=labels.get('reviewer_kind')
    if kind not in ('human','model'):raise ValueError('human or provenance-bound model labels required')
    if kind=='model':
        from model_judge import validate_reference
        provenance_result=validate_reference(packet,labels)
    if labels.get('corpus_sha256')!=packet['corpus_sha256']:raise ValueError('corpus binding mismatch')
    rows=labels.get('labels',[]);ids=[r.get('case_id') for r in rows]
    if len(ids)!=len(set(ids)) or set(ids)!=set(packet['case_ids']):raise ValueError('complete unique case labels required')
    for row in rows:
        if row.get('assessment') not in ('normal','degraded','blocked','unknown'):raise ValueError('assessment missing')
        for key in ('critical_evidence_ids','acceptable_next_actions','material_unknowns'):
            if not isinstance(row.get(key),list) or any(not isinstance(x,str) for x in row[key]):raise ValueError('invalid '+key)
        if not row['acceptable_next_actions'] or any(not x.strip() for x in row['acceptable_next_actions']) or not isinstance(row.get('rationale'),str) or not row['rationale'].strip():raise ValueError('action and rationale required')
        cases=packet.get('corpus',{}).get('cases',[])
        case=next((c for c in cases if c['case_id']==row['case_id']),None)
        if case and not set(row['critical_evidence_ids'])<={o['id'] for o in case['observations']}:raise ValueError('foreign critical evidence reference')
    if kind=='model':return provenance_result
    return {'contract_valid':True,'reviewer_kind':'human','independence_proven':False,'operator_must_verify_trusted_human_submission':True}

def reliability_verdict(trials, required_trials=12, latency_limit=120):
    failures=[]
    for i,t in enumerate(trials):
        if t.get('cleanup_requires_attention'):failures.append({'trial':i,'reason':'test-key cleanup unconfirmed'})
        if t.get('outcome')!='completed':failures.append({'trial':i,'reason':t.get('outcome','unknown')})
        elif t.get('finish_reason')!='stop' or not t.get('schema_valid',False):failures.append({'trial':i,'reason':'truncated or invalid structured output'})
        elif t.get('elapsed_seconds',float('inf'))>latency_limit:failures.append({'trial':i,'reason':'predeclared latency bound exceeded'})
    color='RED' if failures else 'AMBER' if len(trials)!=required_trials else 'GREEN'
    return {'color':color,'scope':'bounded-long-task-reliability','required_trials':required_trials,'observed_trials':len(trials),'failures':failures,'quality_status':'not_scored','production_reliability_proven':False}
