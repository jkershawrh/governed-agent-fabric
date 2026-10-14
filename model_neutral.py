"""Model-neutral request adapters and advisory comparison/result binding.

This module neither qualifies a model nor grants inference/tool permissions.
Candidate profiles include model, runtime, quantization and hardware; contrasting
profiles cannot establish an isolated effect of model weights alone.
"""
from copy import deepcopy
from operational_triage_request_v2 import build_request as raw_request
from operational_triage_request_v3 import build_request as normalized_request

REQUIRED=('workload_revision','procedure_revision','arm','corpus_sha256','rubric_sha256','case_ids','budgets','candidate_profile_sha256')
COMMON=('workload_revision','corpus_sha256','rubric_sha256','case_ids','budgets')

def comparable(a,b,contrast):
    if contrast not in ('candidate','engineering'):
        raise ValueError('unknown contrast')
    missing=[k for k in REQUIRED if not a.get(k) or not b.get(k)]
    differences=[k for k in COMMON if a.get(k)!=b.get(k)]
    if contrast=='candidate':
        differences.extend(k for k in ('procedure_revision','arm') if a.get(k)!=b.get(k))
        if a.get('candidate_profile_sha256')==b.get('candidate_profile_sha256'):
            differences.append('distinct candidate profile required')
    else:
        if a.get('candidate_profile_sha256')!=b.get('candidate_profile_sha256'):
            differences.append('candidate_profile_sha256')
        if a.get('procedure_revision')==b.get('procedure_revision') or a.get('arm')==b.get('arm'):
            differences.append('distinct engineering arm required')
    return {'comparable':not missing and not differences,'contrast':contrast,'missing_bindings':missing,'confounded_fields':differences,'authorizes_execution':False,'boundary':'Comparable protocol bindings only; does not prove execution, semantic quality, statistical superiority or model-weight-only causality.'}

def bind_result(expected,result):
    binding=result.get('binding',{})
    if any(not expected.get(k) or binding.get(k)!=expected[k] for k in REQUIRED):
        raise ValueError('result does not bind exact workload/procedure/profile/corpus/rubric/budgets')
    if result.get('quality') not in ('RED','AMBER','GREEN'):
        raise ValueError('unknown quality')
    bound=deepcopy(result);bound['authorizes_execution']=False
    return bound

def build_candidate_request(case,candidate,arm,output_tokens):
    if arm not in ('raw','normalized') or type(output_tokens) is not int or output_tokens<1:
        raise ValueError('invalid arm or output budget')
    name=candidate.get('request_model',candidate.get('served_model'))
    if not isinstance(name,str) or not name.strip():
        raise ValueError('missing served model')
    request=(raw_request if arm=='raw' else normalized_request)(case,name)
    request['max_tokens']=output_tokens
    return request
