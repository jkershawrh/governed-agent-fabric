"""Pre-run structured decoding for the unchanged bounded triage task."""
from operational_triage_request import build_request as original_request

def build_request(case,model):
    request=original_request(case,model)
    schema={'type':'object','properties':{'assessment':{'type':'string','enum':['normal','degraded','blocked','unknown']},'findings':{'type':'array','items':{'type':'object','properties':{'evidence_ids':{'type':'array','items':{'type':'string'}},'summary':{'type':'string'}},'required':['evidence_ids','summary'],'additionalProperties':False}},'unknowns':{'type':'array','items':{'type':'string'}},'recommended_next_action':{'type':'string'}},'required':['assessment','findings','unknowns','recommended_next_action'],'additionalProperties':False}
    request['response_format']={'type':'json_schema','json_schema':{'name':'operational_triage','strict':True,'schema':schema}}
    return request
