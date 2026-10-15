"""Check short literal quotations in their exact surrounding source context."""
import re
import clause_evidence as v3

PROCEDURE='public-clause-evidence-context-v4'
ADAPTER='litellm-clause-evidence-context'
SCHEMA=v3.SCHEMA
build_messages=v3.build_messages


def surrounding_span(text,start,end):
    boundaries=list(re.finditer(r'[.;!?](?=\s|$)',text))
    left=max([m.end() for m in boundaries if m.end()<=start]+[0])
    right=min([m.end() for m in boundaries if m.start()>=end-1]+[len(text)])
    while left<start and text[left].isspace():left+=1
    while right>end and text[right-1].isspace():right-=1
    return {'start':left,'end':right,'text':text[left:right]}


def check(data,raw):
    result=v3.check(data,raw);trace=result['evidence_check'];status=trace['status']
    trace.update(version=PROCEDURE,quotation_check_status=status,context_span=None,
        scope='Literal quotation/fact binding plus bounded relationship checks in exact source context; no full semantic or negative-claim validation')
    if status not in {'duration_not_bound_to_notice','governing_relationship_missing'}:return result
    span=trace['evidence_span'];context=surrounding_span(data['excerpt'],span['start'],span['end'])
    trace['context_span']=context
    if context['text'].count(raw['fact'])!=1:
        trace['status']='fact_not_unique_in_source_context'
        return result
    relationship=v3.notice_relationship if data['category']=='Notice Period To Terminate Renewal' else v3.law_relationship
    if relationship(context['text'],raw['fact']):
        result['answer']={'decision':'relevant'}
        trace.update(status='supported_from_source_context',intervened=False)
    return result


def plan_for(case,profile):
    plan=v3.plan_for(case,profile);plan['id']='clause-evidence-v4-'+case['id']
    plan['workloads'][0]['id']='baseline-v4'
    model=plan['workloads'][1]
    model.update(id='model-v4',procedure_revision=PROCEDURE,adapter=ADAPTER)
    model['candidates'][0]['id']=profile['id']+'-v4'
    return plan
