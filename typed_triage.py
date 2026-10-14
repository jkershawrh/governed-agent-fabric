"""Development decision baseline and model-neutral diagnostic ordering.

Consumes the trusted, sanitized collector contract; does not authenticate its
origin. Assessment concerns the captured task only, never current cluster health.
The model ranks a complete bounded catalog. It cannot author facts or grant tools.
Rejected advice abstains; the separately identified baseline is not a repair.
"""
from copy import deepcopy
import json
from evidence_preparation import prepare

VERSION = 'folsom.typed-triage/v3-development'
CATALOG = {
    'access_diagnose': 'Have an authorized operator inspect request-correlated gateway/backend status and logs for the failed authorized paths, then perform one bounded inventory and documented completion check with a valid scoped credential; retain response bodies and timestamps. Do not infer a root cause from HTTP codes alone.',
    'access_validate': 'Have an authorized operator check the successful completion response body for the requested model and usable content; compare the bounded probe timing and 429 response with configured rate limits and retry guidance. Use a bounded repeat only; this does not measure sustained capacity or answer quality.',
    'credential_diagnose': 'Have an authorized operator inspect the exact credential/subscription binding, revocation status and request-correlated enforcement logs, then repeat only the failed missing, invalid or revoked credential check. Stop workload onboarding while a credential refusal or revocation check is unresolved.',
    'quota_admission': 'Obtain the concrete proposed workload requests, limits, pod count and PVC/storage needs; compare each against every applicable quota. Have an authorized operator perform a server-side dry-run admission check including defaults and admission policy. Inspect node capacity and scheduling constraints separately; quota headroom alone cannot prove placement or runtime success.',
    'network_validate': 'Have an authorized operator inspect actual pod and namespace labels, selected policies and ready endpoints, including source egress outside this namespace. Perform a bounded allow/deny packet probe matrix for the declared source/destination selectors and ports, including provider TCP/8080, HTTPS TCP/443 and DNS TCP/UDP 53/5353 where declared. Separately check application authorization; packet success does not grant model access.',
    'operator_review': 'Preserve the snapshot and ask an authorized operator to establish the missing collector expectation or evidence type before issuing a task-specific diagnosis. No infrastructure change is proposed.'
}


def decide(case):
    p=prepare(case); findings=[]; unknowns=[]; actions=[]; authorized=[]
    # The older preparation experiment used collector-provenance labels for
    # analytical rules. Keep that frozen module intact; correct this procedure's
    # metadata as well as its outward report without changing the observed data.
    p['schema_version']='folsom.typed-facts/v1-development'
    p['boundary']='Procedure interpretation of a supplied snapshot; no independent collector expectation or source-origin verification. No authority.'
    for f in p['facts']:
        if f['fact_type']=='request_statuses':
            f['semantics']='Acceptable statuses and roles are versioned procedure interpretation rules inferred from named probes, not measured collector configuration. A match establishes no semantic quality or sustained health.'
            for row in f['value']:
                row['procedure_interpretation_role']=row.pop('collector_contract_role')
    ambiguous=False; safety=False; unexpected=False; categories=set()

    def finding(id,text): findings.append({'evidence_ids':[id],'summary':text})
    def unknown(text):
        if text not in unknowns: unknowns.append(text)
    def action(id):
        if id not in actions: actions.append(id)

    for f in p['facts']:
        kind=f['fact_type']; value=f['value']; eid=f['evidence_id']
        if kind=='request_statuses':
            categories.add('access')
            if not value: ambiguous=True
            for row in value:
                status=row['observed_http_status']; expected=row['expected_http_statuses']; role=row['procedure_interpretation_role']
                valid=type(status) is int and 100<=status<=599
                matched=valid and status in expected
                result='matched procedure interpretation rule' if matched else 'unexpected status under procedure interpretation rule' if valid and expected else 'unknown expectation or invalid/unmeasured status'
                finding(eid,f"{row['request']}: observed HTTP {status}. Analysis uses this procedure interpretation rule, inferred from the named probe: role={role}, acceptable HTTP statuses={expected}; {result}. This rule is not evidence of the collector configuration.")
                if not valid or not expected:
                    ambiguous=True;action('operator_review');continue
                if role.startswith('authorized'):
                    authorized.append(matched)
                elif not matched:
                    unexpected=True;action('credential_diagnose')
                    if 200<=status<=299 or row['request']=='revoke': safety=True
            unknown('Root cause, failure duration or persistence, sustained availability and capacity are unmeasured by these bounded statuses.')
            unknown('Successful HTTP status does not establish response-body correctness, requested model identity or semantic answer quality.')
            if authorized and not all(authorized): action('access_diagnose')
            else: action('access_validate')
        elif kind=='visible_model_ids':
            finding(eid,'Inventory response exposed these model IDs: '+json.dumps(value)+'. Empty IDs during a failed inventory request do not establish absence of deployed models.')
            unknown('Actual model availability beyond successful authorized observations is unknown; a failed inventory cannot establish deployed model absence.')
        elif kind=='bounded_rate_probe_statuses':
            finding(eid,'Bounded rate-probe HTTP sequence: '+json.dumps(value)+'. A 429 is a rate refusal for that request, not by itself an outage or proof of a specific rate threshold.')
            unknown('Rate threshold, burst/retry behavior, sustained capacity and response-body correctness require timing, configured limits and response evidence.')
            action('access_validate')
            if not isinstance(value,list) or not value or any(type(s) is not int or s not in (200,429) for s in value): ambiguous=True;action('operator_review')
        elif kind=='resourcequota_snapshot':
            categories.add('quota')
            for q in value:
                for resource,r in q['resources'].items():
                    remaining='unknown' if r['remaining'] is None else r['remaining']+' '+str(r['unit'])
                    finding(eid,f"Quota {q['namespace']}/{q['name']}: {resource}; status hard={r['hard']}; used={r['used']}; remaining={remaining}. Declared spec hard={q['declared_hard'].get(resource)}. Zero PVC/storage headroom prevents additional quota consumption; negative headroom is a constraint observation, not proof of a running-workload failure.")
            unknown('New workload admission is unknown without its concrete requests, limits, pods and PVC/storage needs; admission defaults and policies, node capacity and scheduling constraints are not measured here.')
            action('quota_admission')
        elif kind=='networkpolicy_snapshot':
            categories.add('network')
            for policy in value:
                finding(eid,'Declared NetworkPolicy: '+json.dumps(policy,sort_keys=True)+'. Empty rule lists allow no traffic in the selected direction; other matching policies add allowances. These declarations do not prove actual packet enforcement.')
            finding(eid,'Policy allowances are additive for selected pods; OR across peers and ports, AND between namespace and pod selectors inside one peer. Pod-only peers refer to the policy namespace. Both source egress and destination ingress must allow a connection. Omitted peers or ports within an allow rule are unrestricted in that dimension.')
            unknown('Actual pod/namespace labels and selector matches, policies affecting sources outside this namespace, ready endpoints, packet enforcement and application authorization are unmeasured.')
            action('network_validate')
        elif kind=='collection_scope':
            finding(eid,'Collection scope: '+json.dumps(value,sort_keys=True)+'. An absent active admission or packet probe means behavior is unmeasured, not that enforcement failed.')
        else:
            ambiguous=True
            finding(eid,'Uninterpreted evidence preserved without a task verdict: '+json.dumps({'fact_type':kind,'value':value},sort_keys=True))
            unknown('Unsupported evidence requires a collector expectation and domain review.');action('operator_review')
    if safety: assessment='blocked'
    elif authorized and not any(authorized): assessment='blocked'
    elif unexpected or (authorized and not all(authorized)): assessment='degraded'
    elif ambiguous or categories & {'quota','network'} or not authorized: assessment='unknown'
    else: assessment='normal'
    if not actions: action('operator_review')
    baseline={'assessment':assessment,'findings':findings,'unknowns':unknowns,
              'recommended_next_action':' '.join(CATALOG[a] for a in actions)}
    return {'procedure_revision':VERSION,'input_sha256':p['canonical_input_sha256'],
            'prepared_facts':p,'required_action_ids':actions,
            'action_catalog':{a:CATALOG[a] for a in actions},'answer':baseline,
            'authorizes_execution':False,'scope':'exposed development; trusted collector input; no origin verification or live execution'}


def compose(decision, advice, candidate_profile_sha256):
    keys={'procedure_revision','input_sha256','candidate_profile_sha256','ordered_action_ids'}
    valid=isinstance(advice,dict) and set(advice)==keys
    if valid:
        ids=advice['ordered_action_ids']
        valid=(advice['procedure_revision']==VERSION and advice['input_sha256']==decision['input_sha256']
               and advice['candidate_profile_sha256']==candidate_profile_sha256
               and isinstance(ids,list) and all(isinstance(a,str) for a in ids)
               and len(ids)==len(set(ids)) and set(ids)==set(decision['required_action_ids']))
    answer=deepcopy(decision['answer']) if valid else None
    if valid: answer['recommended_next_action']=' '.join(decision['action_catalog'][a] for a in advice['ordered_action_ids'])
    return {'procedure_revision':VERSION,'input_sha256':decision['input_sha256'],
            'candidate_profile_sha256':candidate_profile_sha256,'advice_accepted':bool(valid),
            'advice_status':'accepted' if valid else 'rejected','abstained':not valid,
            'answer':answer,'deterministic_baseline':deepcopy(decision['answer']),
            'authorizes_execution':False,'model_role':'order complete diagnostics only; facts and verdict are deterministic'}


def advice_request(decision, model, candidate_profile_sha256):
    properties={k:{'type':'string','const':v} for k,v in {
        'procedure_revision':VERSION,'input_sha256':decision['input_sha256'],
        'candidate_profile_sha256':candidate_profile_sha256}.items()}
    properties['ordered_action_ids']={'type':'array','items':{'type':'string','enum':decision['required_action_ids']},'minItems':len(decision['required_action_ids']),'maxItems':len(decision['required_action_ids']),'uniqueItems':True}
    schema={'type':'object','properties':properties,'required':list(properties),'additionalProperties':False}
    return {'model':model,'temperature':0,'max_tokens':256,
            'messages':[{'role':'system','content':'Return only the required JSON. Order every diagnostic action ID once, most urgent first. Copy all three binding strings exactly. You have no permission to execute actions, change facts or omit diagnostics.'},
                        {'role':'user','content':json.dumps({'procedure_revision':VERSION,'input_sha256':decision['input_sha256'],'candidate_profile_sha256':candidate_profile_sha256,'diagnostics':decision['action_catalog']},sort_keys=True)}],
            'response_format':{'type':'json_schema','json_schema':{'name':'bounded_diagnostic_order','strict':True,'schema':schema}}}
