"""Notice-forms v1: conditional-termination review, election-notice support and calendar-date facts.

Extends the unchanged renewal-scope v2 checker with three bounded source rules repairing the
pre-existing grammar boundaries diagnosed by the complete fresh v4 qualification: a termination
notice expressly conditioned on automatic renewal requires review; a non-renewal notice in verb
form ("notifies ... of its election not to renew") can support a literal fact; and a calendar
date can be the defining fact of a renewal-cancellation clause. The raw proposal, its digest and
the complete prior trace are preserved. This is a development checker with no adapter, worker,
execution authority or general entailment, negative-claim or legal validation claim.
"""
from copy import deepcopy
import re

import clause_evidence_renewal_scope_v2 as prior
import clause_evidence_alignment as v5
import clause_evidence_context as v4
import clause_evidence_composition as v7


PROCEDURE='public-clause-notice-forms-v1'
SCHEMA=prior.SCHEMA
build_messages=prior.build_messages
NOTICE='Notice Period To Terminate Renewal'
CONDITIONAL_TERMINATION=re.compile(r'\b(?:shall|will)\s+terminate\b[^.;]{0,160}?'
    r'\bsubject\s+to\s+(?:any\s+)?automatic\s+(?:renewal|extension)\b',re.I)
ELECTION_NOTICE=re.compile(r'\b(?:notify|notifies|notified|notifying)\b[^.;]{0,160}?'
    r'\bnot\s+to\s+(?:renew|extend)\b',re.I)
NEGATED_VERB=re.compile(r'\bnot\s+(?:never\s+)?(?:notify|notifies|notified|notifying)\b',re.I)
TIMING_AFTER=re.compile(r"\s*['’]?\s*(?:prior\s+to|before\b|in\s+advance|on\s+or\s+before|by\b)",re.I)
MONTHS='January|February|March|April|May|June|July|August|September|October|November|December'
DATE_FACT=re.compile(r'('+MONTHS+r')\s+(\d{1,2})(?:st|nd|rd|th)?$',re.I)
DAYS=dict(zip('january february march april may june july august september october november december'.split(),
              (31,29,31,30,31,30,31,31,30,31,30,31)))
DATE_MACHINERY=re.compile(r'\b(?:renew\w*|cancell\w*|terminat\w*|expir\w*|extend\w*)\b',re.I)
DEADLINE_BEFORE=re.compile(r'\b(?:on\s+or\s+before|before|by|prior\s+to|no\s+later\s+than)\s*$',re.I)
UNSAFE_PURPOSE=re.compile(r'\b(?:payment|invoice|payable|fee|breach|cure|default)\b',re.I)


def normalized_range(positions,start,end):
    found=[index for index,(a,b) in enumerate(positions) if a<end and b>start]
    return found[0],found[-1]+1


def original_span(sentence,positions,start,end):
    left=sentence['start']+positions[start][0];right=sentence['start']+positions[end-1][1]
    return {'start':left,'end':right,'text':sentence['text'][positions[start][0]:positions[end-1][1]]}


def election_support(text,fact):
    """A non-renewal notice in verb form carrying this literal fact with explicit timing."""
    sentence=v4.surrounding_span(text,fact['start'],fact['end'])
    normalized,positions=v5.normalized(sentence['text'])
    if UNSAFE_PURPOSE.search(normalized) or NEGATED_VERB.search(normalized):return None
    form=ELECTION_NOTICE.search(normalized)
    if form is None:return None
    start,end=normalized_range(positions,fact['start']-sentence['start'],fact['end']-sentence['start'])
    if TIMING_AFTER.match(normalized,end) is None:return None
    return {'fact_span':fact,'context_span':sentence,
            'notice_form_span':original_span(sentence,positions,form.start(),form.end()),
            'fact_scope':'classification_only_election_notice_form'}


def date_support(text,raw,old):
    """A calendar date as the defining fact of a renewal-cancellation deadline."""
    fact=raw['fact']
    if not isinstance(fact,str):return None
    parsed=DATE_FACT.fullmatch(fact.strip())
    if parsed is None or not 1<=int(parsed.group(2))<=DAYS[parsed.group(1).lower()]:return None
    quote=old.get('evidence_span')
    if quote is None:return None
    found=v5.matches(quote['text'],fact.strip(),words=True)
    if len(found)!=1:return None
    span={'start':quote['start']+found[0]['start'],'end':quote['start']+found[0]['end'],
          'text':found[0]['text']}
    sentence=v4.surrounding_span(text,span['start'],span['end'])
    normalized,positions=v5.normalized(sentence['text'])
    if UNSAFE_PURPOSE.search(normalized) or not DATE_MACHINERY.search(normalized):return None
    start,end=normalized_range(positions,span['start']-sentence['start'],span['end']-sentence['start'])
    if not DEADLINE_BEFORE.search(normalized[:start]):return None
    return {'fact_span':span,'context_span':sentence,
            'fact_scope':'classification_only_calendar_date_cancellation'}


def conditional_termination(text,trace):
    """A supported termination notice expressly conditioned on automatic renewal requires review."""
    fact=trace.get('fact_span')
    if not isinstance(fact,dict):return None
    sentence=v4.surrounding_span(text,fact['start'],fact['end'])
    normalized,positions=v5.normalized(sentence['text'])
    match=CONDITIONAL_TERMINATION.search(normalized)
    if match is None:return None
    return [original_span(sentence,positions,match.start(),match.end())]


def check(data,raw):
    result=prior.check(data,raw);old=deepcopy(result['evidence_check']);trace=deepcopy(old)
    trace.update(version=PROCEDURE,prior_renewal_scope_check=old,conditional_termination_spans=[],
                 notice_form_span=None,
                 scope='Bounded notice-form rules: conditional-termination review, election-notice '
                       'support and calendar-date facts; no general entailment, negative-claim or legal validation')
    result['evidence_check']=trace
    if data['category']!=NOTICE:return result
    text=data['excerpt']
    if raw['decision']=='relevant' and old['status'] in ('source_relationship_missing','fact_not_source_bound'):
        derived=None
        for candidate in old.get('candidate_fact_spans') or []:
            derived=election_support(text,candidate)
            if derived is not None:break
        if derived is None and not (old.get('candidate_fact_spans') or []):
            derived=date_support(text,raw,old)
        if derived is not None:
            trace.update(derived)
            trace.update(status={'classification_only_election_notice_form':'supported_nonrenewal_election_notice',
                                 'classification_only_calendar_date_cancellation':'supported_calendar_date_cancellation'
                                 }[derived['fact_scope']],intervened=False,
                         supporting_fact_spans=[derived['fact_span']])
            result['answer']={'decision':'relevant'}
    if result['answer']['decision']=='relevant' and raw['decision']=='relevant':
        conditional=conditional_termination(text,trace)
        if conditional is not None:
            trace.update(conditional_termination_spans=conditional,status='conditional_termination_review',
                         intervened=True)
            result['answer']={'decision':'needs_review'}
    return result
