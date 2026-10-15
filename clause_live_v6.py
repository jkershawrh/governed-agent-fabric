"""Optional proxy integration; the independently tested checker is unchanged."""
import clause_evidence_alignment as v5
from clause_evidence_relations import PROCEDURE, SCHEMA, build_messages, check
from proxy_inference import validate_profile

ADAPTER = 'litellm-clause-source-relations'


def plan_for(case, profile):
    validate_profile(profile)
    if profile['max_tokens'] != 128 or profile['timeout_seconds'] != 30:
        raise ValueError('Relationship adapter requires 128 output tokens and 30-second HTTP limit')
    plan = v5.plan_for(case, profile)
    plan['id'] = 'clause-evidence-v6-' + case['id']
    plan['workloads'][0]['id'] = 'baseline-v6'
    model = plan['workloads'][1]
    model.update(id='model-v6', procedure_revision=PROCEDURE, adapter=ADAPTER)
    model['candidates'][0]['id'] = profile['id'] + '-v6'
    return plan
