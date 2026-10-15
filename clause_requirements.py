"""Revised prompt procedure and separately pinned authored diagnostic references."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
from jsonschema import Draft202012Validator
import clause_decision as clause

PROCEDURE='public-clause-requirements-v2'
ADAPTER='litellm-clause-requirements'
VERIFIER='authored-clause-requirements-v1'
AUTHORED_PATH=Path(__file__).resolve().parent/'contracts/clause-requirements-diagnostics-v1.json'
AUTHORED_SHA256='9ab4d70347a948d1fca4df983492b1fea4d12e16afabf42637dc890fb7beea92'


def load_authored(path=AUTHORED_PATH):
    try:
        raw=Path(path).read_bytes()
        if hashlib.sha256(raw).hexdigest()!=AUTHORED_SHA256:
            raise ValueError('Diagnostic binding changed')
        return json.loads(raw)['cases']
    except (OSError,ValueError,KeyError):
        raise ValueError('Missing or changed authored diagnostic evidence') from None


def valid_reference(case):
    try:return any(case==row for row in load_authored())
    except ValueError:return False


def verify(case,answer):
    if not valid_reference(case):return 'AMBER'
    return 'GREEN' if Draft202012Validator(clause.SCHEMA).is_valid(answer) and answer==case['reference'] else 'RED'


def build_messages(data):
    messages=clause.build_messages(data)
    if data['category']=='Notice Period To Terminate Renewal':
        messages[0]['content']+=' Before deciding, check the defining facts in the relevant provision separately: '
        messages[0]['content']+=('whether notice prevents or terminates renewal, and whether the required notice duration '
            'has an explicit amount AND an explicit time unit attached to that notice duration. '
            'A number followed by prior or before does not supply a unit. Do not silently repair an omission. '
            'A payment period, breach-cure period or renewal-term length elsewhere in the excerpt cannot supply '
            'a missing notice-period unit. Relevant requires all defining information. If a potentially matching '
            'provision lacks defining information, return needs_review. If no matching provision is visible, return irrelevant.')
        examples=[
            ('Late payment may be cured within seven days. To prevent renewal, a party must give written notice at least 45 before expiry.','needs_review'),
            ('Late payment may be cured within seven days. To prevent renewal, a party must give written notice at least 45 weeks before expiry.','relevant')]
        authored=[]
        for excerpt,decision in examples:
            authored.extend([{'role':'user','content':json.dumps({'category':data['category'],
                'definition':clause.b.DEFINITIONS[data['category']],'excerpt':excerpt})},
                {'role':'assistant','content':json.dumps({'decision':decision})}])
        messages[-1:-1]=authored
    else:
        messages[0]['content']+=(' Check that the governing-law provision supplies a concrete visible jurisdiction '
            'for this agreement. A company address or incorporation jurisdiction is not that governing-law fact. '
            'A potentially matching provision whose defining jurisdiction is missing or redacted requires review.')
    return messages


def plan_for(case,profile,*,procedure=PROCEDURE):
    if procedure not in (clause.PROCEDURE,PROCEDURE):raise ValueError('Unknown requirements procedure')
    if valid_reference(case):verifier=VERIFIER
    elif clause.valid_reference(case):verifier=clause.VERIFIER
    else:raise ValueError('Unrecognized reference scope')
    arm='v2' if procedure==PROCEDURE else 'v1'
    plan=clause.plan_for(case,{'id':'lexical-v1'},live=False)
    plan['id']='clause-requirements-'+arm+'-'+case['id']
    plan['workloads'][0].update(id='baseline-'+arm,verifier=verifier)
    model=clause.plan_for(case,profile,live=True)['workloads'][0]
    model.update(id='model-'+arm,verifier=verifier,procedure_revision=procedure,
                 adapter=ADAPTER if arm=='v2' else 'litellm-clause-three-way')
    model['candidates'][0]['id']=profile['id']+'-'+arm
    plan['workloads'].append(model)
    return plan
