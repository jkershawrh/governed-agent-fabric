"""Versioned schema-constrained variant; original evidence, prompt and acceptance retained."""
from long_task_request import build_request as original

def build_request(snapshot, model):
    body=original(snapshot,model)
    finding={'type':'object','properties':{'evidence_ids':{'type':'array','items':{'type':'string','enum':sorted(snapshot['facts'])},'minItems':1},'summary':{'type':'string'}},'required':['evidence_ids','summary'],'additionalProperties':False}
    schema={'type':'object','properties':{'assessment':{'type':'string','enum':['normal','degraded','blocked','unknown']},'findings':{'type':'array','items':finding,'minItems':3,'maxItems':3},'unknowns':{'type':'array','items':{'type':'string'}},'recommended_next_action':{'type':'string'}},'required':['assessment','findings','unknowns','recommended_next_action'],'additionalProperties':False}
    body['response_format']={'type':'json_schema','json_schema':{'name':'operational_review','strict':True,'schema':schema}}
    return body
