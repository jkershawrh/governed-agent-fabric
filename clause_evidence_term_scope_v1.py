"""Bounded explicit initial-term/monthly-notice derivation over unchanged v7."""
from copy import deepcopy
import re
import clause_evidence_composition as prior

PROCEDURE='public-clause-explicit-monthly-scope-v1'
SCHEMA=prior.SCHEMA
build_messages=prior.build_messages
HEADER=re.compile(
    r'(?P<initial>(?:after|following) (?:an|the) initial (?P<initial_duration>'+prior.DURATION.pattern+r') term), '
    r'(?P<renewal>(?:this|the) agreement (?:(?:shall|will) continue|continues) month(?: |-)to(?: |-)month) '
    r'(?P<notice>unless (?:a|either) party (?:gives|provides|delivers) written notice of (?:termination|non-renewal) at least) ',re.I)
DEADLINE=re.compile(r' (?P<deadline>before (?:the(?: current)?|each) month ends)',re.I)
LABEL=re.compile(r'[a-z][a-z0-9-]*(?: [a-z][a-z0-9-]*){0,4} (?:service|plans?|subscriptions?)',re.I)
UNSUPPORTED_LABEL=re.compile(r'\b(?:but|unless|except|provided|subject|until|if|only|waiv\w*|renew\w*|term\w*|notice)\b',re.I)


def support(text,context,fact):
    normalized,positions=prior.v5.normalized(context['text'])
    if prior.UNSAFE.search(normalized):return None
    header=HEADER.match(normalized)
    if not header or prior.duration_value(header['initial_duration']) is None:return None
    def source(start,end):
        return prior.v5.span(text,context['start']+positions[start][0],context['start']+positions[end-1][1])
    end=len(normalized)-1 if normalized.endswith('.') else len(normalized)
    cursor=header.end();entries=[]
    while cursor<end and len(entries)<4:
        duration=prior.DURATION.match(normalized,cursor)
        if not duration or prior.duration_value(duration.group()) is None:return None
        deadline=DEADLINE.match(normalized,duration.end())
        if not deadline:return None
        cursor=deadline.end();condition=None;label=None
        if normalized.startswith(' for ',cursor):
            condition_start=cursor;label_start=cursor+5
            separator=re.search(r' (?:and|or) ',normalized[label_start:end])
            label_end=label_start+separator.start() if separator else end
            label=normalized[label_start:label_end]
            if not LABEL.fullmatch(label) or UNSUPPORTED_LABEL.search(label):return None
            condition=source(condition_start,label_end);cursor=label_end
        entries.append({'fact_span':source(duration.start(),duration.end()),
                        'deadline_span':source(deadline.start('deadline'),deadline.end('deadline')),
                        'condition_span':condition,'label':label})
        if cursor==end:break
        separator=re.match(r' (?:and|or) ',normalized[cursor:end])
        if not separator:return None
        cursor+=separator.end()
    if cursor!=end or not entries:return None
    if len(entries)>1 and (any(e['label'] is None for e in entries)
                           or len({e['label'] for e in entries})!=len(entries)):return None
    for entry in entries:
        if (entry['fact_span']['start'],entry['fact_span']['end'])==(fact['start'],fact['end']):
            return {k:v for k,v in entry.items() if k!='label'} | {
                'context_span':context,'initial_term_span':source(header.start('initial'),header.end('initial')),
                'renewal_context_span':source(header.start('renewal'),header.end('renewal')),
                'notice_action_span':source(header.start('notice'),header.end('notice')),
                'fact_scope':'classification_only_explicit_initial_to_monthly_notice'}
    return None


def check(data,raw):
    result=prior.check(data,raw);old=deepcopy(result['evidence_check']);trace=deepcopy(old)
    trace.update(version=PROCEDURE,prior_v7_check=old,initial_term_span=None,notice_action_span=None,deadline_span=None,
                 scope='Bounded explicit post-initial monthly notice support; no general entailment, negative-claim or legal validation')
    result['evidence_check']=trace
    if (data['category']!='Notice Period To Terminate Renewal' or raw['decision']!='relevant'
            or old['status']!='source_relationship_missing' or old['evidence_span'] is None):return result
    text=data['excerpt'];quote=old['evidence_span'];wanted=prior.duration_value(raw['fact'])
    if wanted is None:return result
    for match in prior.durations(text):
        if not (quote['start']<=match.start() and match.end()<=quote['end']
                and prior.duration_value(match.group())==wanted):continue
        fact=prior.v5.span(text,match.start(),match.end());context=prior.v4.surrounding_span(text,fact['start'],fact['end'])
        derived=support(text,context,fact)
        if derived is not None:
            trace.update(derived);trace.update(status='supported_explicit_monthly_scope',intervened=False,supporting_fact_spans=[derived['fact_span']])
            result['answer']={'decision':'relevant'};break
    return result
