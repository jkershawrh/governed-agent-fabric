"""Renewal-scope v2: post-initial continuation support and renewal-instruction conflict checks.

Extends the unchanged v1 monthly-scope checker with two bounded source rules:
an explicitly identified finite initial term followed by explicit continuation can
support a termination-notice duration, and a renewal-request notice contradicted by
automatic renewal on its absence requires review instead of silent acceptance.
The raw proposal, its digest and the complete prior trace are preserved. This is a
development checker with no adapter, worker, execution authority or general
entailment, negative-claim or legal validation claim.
"""
from copy import deepcopy
import re

import clause_evidence_term_scope_v1 as prior
import clause_evidence_alignment as v5
import clause_evidence_context as v4
import clause_evidence_composition as v7


PROCEDURE='public-clause-renewal-scope-v2'
SCHEMA=prior.SCHEMA
build_messages=prior.build_messages
NOTICE='Notice Period To Terminate Renewal'
ORDINALS=dict(zip(('first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth '
    'thirteenth fourteenth fifteenth sixteenth seventeenth eighteenth nineteenth twentieth thirtieth '
    'fortieth fiftieth').split(),(1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,30,40,50)))
AGREEMENT=r'(?:this|the)\s+(?:letter\s+)?(?:agreement|contract)'
# A renewal-request notice states a purpose to renew; it is not notice of non-renewal.
RENEWAL_REQUEST=re.compile(r'\b(?:wishing|desiring|seeking|wanting|electing|intending)\s+to\s+renew\b'
    r'|\b(?:notice|notification)\b[^,.;]{0,80}?\b(?:intention|desire|wish|election)\s+to\s+renew\b'
    r'|\bnotice\s+(?:of|for)\s+renewal\b|\brequest\s+to\s+renew\b|\brequesting\s+renewal\b',re.I)
AGREEMENT_REF=re.compile(r'\b'+AGREEMENT+r'\b',re.I)
ABSENCE_REFERENCE=re.compile(r'\b(?:does|do|shall|has|did)\s+not\b[^,.;]{0,60}?\bgive\b[^,.;]{0,60}?'
    r'\b(?:such|the|that|said|aforementioned)\s+(?:notice|notification)\b'
    r'|\b(?:in\s+)?(?:the\s+)?absence\s+of\s+(?:such|the|that|said)\s+(?:notice|notification)\b'
    r'|\b(?:such|the|that|said)\s+(?:notice|notification)\s+(?:is\s+)?not\s+(?:given|provided|received)\b'
    r'|\bfails?\s+to\s+give\b[^,.;]{0,40}?\b(?:such|the|that|said)\s+(?:notice|notification)\b',re.I)
AUTOMATIC_RENEWAL=re.compile(r'\b(?:'+AGREEMENT+r'|the\s+term\s+of\s+'+AGREEMENT+r')\b[^,.;]{0,60}?'
    r'\b(?:shall|will)\s+(?:be\s+)?automatically\s+(?:renewed|renew\w*|extend\w*|be\s+extended)\b',re.I)
# The initial term must be an identified finite scope inside the same agreement sentence.
INITIAL_SCOPE=re.compile(r'\b'+AGREEMENT+r'\s+(?:shall|will)\s+(?:commence\s+[^,.;]{0,120}?\s+and\s+)?'
    r'(?:continue(?:\s+in\s+full\s+force\s+and\s+effect)?|remain\s+in\s+(?:full\s+force\s+and\s+)?'
    r'(?:effect|force))\s+(?P<initial>for\s+an?\s+initial\s+(?P<init_dur>'+v7.DURATION.pattern+r')'
    r'|until\s+the\s+end\s+of\s+the\s+(?P<ord_word>[a-z]+)\s*\(\s*(?P<ord_num>\d+)\w{0,2}\s*\)\s*'
    r'(?:(?:contract|renewal|initial)\s+)?years?)\b',re.I)
# Continuation must share the agreement subject; no optional, negated or borrowed link.
CONTINUATION=re.compile(r'\s*,?\s*and\s+(?P<cont>(?:shall|will)\s+continue(?:\s+in\s+full\s+force\s+and\s+effect)?)'
    r'\s+thereafter\b',re.I)
THEREAFTER_OPENING=re.compile(r'^(?P<pre>thereafter\s*,\s*)?'+AGREEMENT+r'\s+'
    r'(?P<cont>(?:shall|will)\s+continue(?:\s+thereafter)?)\b',re.I)
INITIAL_TERM_SENTENCE=re.compile(r'^the\s+initial\s+term\s+of\s+'+AGREEMENT+r'\s+is\s+'
    r'(?P<dur>'+v7.DURATION.pattern+r')\.?$',re.I)
NOTICE_ACTION=re.compile(r'\s+until\s+terminated\s+by\s+either\s+(?:party|parties)\s+'
    r'(?P<action>upon|by\s+providing)\s+',re.I)
WRITTEN_NOTICE=re.compile(r"\s*['’]?\s*prior\s+written\s+(?:notice|notification)\b",re.I)
SENTENCE_END=re.compile(r'[.;!?](?=\s|$)')
PARAGRAPH_BREAK=re.compile(r'\n\s*\n')


def sentences(text):
    bounds=list(SENTENCE_END.finditer(text));spans=[];start=0
    for bound in bounds:
        if bound.end()>start:spans.append((start,bound.end()))
        start=bound.end()
    if start<len(text):spans.append((start,len(text)))
    rows=[]
    for start,end in spans:
        while start<end and text[start].isspace():start+=1
        while end>start and text[end-1].isspace():end-=1
        if start<end:rows.append({'start':start,'end':end,'text':text[start:end]})
    return rows


def normalized_range(positions,start,end):
    """Map an original-text range inside one sentence onto its normalized indices."""
    found=[index for index,(a,b) in enumerate(positions) if a<end and b>start]
    return found[0],found[-1]+1


def original_span(sentence,positions,start,end):
    left=sentence['start']+positions[start][0];right=sentence['start']+positions[end-1][1]
    return {'start':left,'end':right,'text':sentence['text'][positions[start][0]:positions[end-1][1]]}


def renewal_request_span(text,fact):
    """Locate a renewal-request purpose in the clause that actually carries the fact."""
    sentence=v4.surrounding_span(text,fact['start'],fact['end'])
    normalized,positions=v5.normalized(sentence['text'])
    start,end=normalized_range(positions,fact['start']-sentence['start'],fact['end']-sentence['start'])
    left=max([m.end() for m in re.finditer(r'[;,]',normalized[:start])]+[0])
    right=min([m.start() for m in re.finditer(r'[;,]',normalized[end:])]+[len(normalized)])+end
    match=RENEWAL_REQUEST.search(normalized,left,right)
    if match is None:return None
    return original_span(sentence,positions,match.start(),match.end())


def conflicting_instructions(text):
    """A renewal-request notice followed by automatic renewal on absence of that notice."""
    rows=sentences(text)
    for previous,current in zip(rows,rows[1:]):
        if PARAGRAPH_BREAK.search(text[previous['end']:current['start']]):continue
        request_text,request_positions=v5.normalized(previous['text'])
        absence_text,_=v5.normalized(current['text'])
        request=RENEWAL_REQUEST.search(request_text)
        if (request is None or not AGREEMENT_REF.search(request_text)
                or not ABSENCE_REFERENCE.search(absence_text)
                or not AUTOMATIC_RENEWAL.search(absence_text)):continue
        return {'spans':[previous,current],
                'purpose':original_span(previous,request_positions,request.start(),request.end())}
    return None


def prior_sentence(text,sentence):
    rows=sentences(text)
    for index,row in enumerate(rows):
        if row['start']==sentence['start'] and row['end']==sentence['end'] and index>0:
            previous=rows[index-1]
            if (PARAGRAPH_BREAK.search(text[previous['end']:sentence['start']])
                    or sentence['end']-previous['start']>700):return None
            return previous
    return None


def support(text,fact):
    """Derive post-initial-continuation support with exact spans, or refuse."""
    sentence=v4.surrounding_span(text,fact['start'],fact['end'])
    normalized,positions=v5.normalized(sentence['text'])
    if v7.UNSAFE.search(normalized):return None
    start,end=normalized_range(positions,fact['start']-sentence['start'],fact['end']-sentence['start'])
    if WRITTEN_NOTICE.match(normalized,end) is None:return None
    action=None
    for match in NOTICE_ACTION.finditer(normalized,0,start):
        if not normalized[match.end():start].strip():action=match
    if action is None:return None
    result={'context_span':sentence,'fact_span':fact,
            'notice_action_span':original_span(sentence,positions,action.start(),action.end()),
            'fact_scope':'classification_only_post_initial_continuation_notice'}
    scope=INITIAL_SCOPE.search(normalized,0,action.start())
    if scope is not None:
        if scope.group('init_dur') is not None and v7.duration_value(scope.group('init_dur')) is None:return None
        if scope.group('ord_word') is not None and ORDINALS.get(scope.group('ord_word').lower()) \
                !=int(scope.group('ord_num')):return None
        for continued in CONTINUATION.finditer(normalized,scope.end(),action.start()):
            if (normalized[scope.end():continued.start()].strip(' ,')
                    or normalized[continued.end():action.start()].strip()):continue
            return result|{'initial_term_span':original_span(sentence,positions,
                            scope.start('initial'),scope.end('initial')),
                'renewal_context_span':original_span(sentence,positions,
                            continued.start('cont'),continued.end())}
        return None
    opening=THEREAFTER_OPENING.match(normalized)
    if (opening is None or opening.group('pre') is None and 'thereafter' not in opening.group('cont')
            or opening.end()>action.start() or normalized[opening.end():action.start()].strip()):return None
    previous=prior_sentence(text,sentence)
    if previous is None:return None
    previous_normalized,previous_positions=v5.normalized(previous['text'])
    if v7.UNSAFE.search(previous_normalized):return None
    identified=INITIAL_TERM_SENTENCE.match(previous_normalized)
    if identified is None or v7.duration_value(identified.group('dur')) is None:return None
    return result|{'initial_term_span':previous,
        'renewal_context_span':original_span(sentence,positions,opening.start(),opening.end())}


def check(data,raw):
    result=prior.check(data,raw);old=deepcopy(result['evidence_check']);trace=deepcopy(old)
    trace.update(version=PROCEDURE,prior_term_scope_check=old,notice_purpose_span=None,conflict_spans=[],
        scope='Bounded post-initial continuation support and renewal-instruction conflict checks; '
              'no general entailment, negative-claim or legal validation')
    result['evidence_check']=trace
    if data['category']!=NOTICE:return result
    text=data['excerpt']
    # A visible conflict requires review for every proposal; positive support cannot follow it.
    conflict=conflicting_instructions(text)
    if conflict is not None:
        trace.update(conflict_spans=conflict['spans'],notice_purpose_span=conflict['purpose'],
                     status='conflicting_renewal_instructions',intervened=True)
        result['answer']={'decision':'needs_review'}
        return result
    if raw['decision']!='relevant':return result
    candidates=old.get('candidate_fact_spans') or []
    # A notice whose purpose is to request renewal does not establish a non-renewal requirement.
    for fact in candidates:
        purpose=renewal_request_span(text,fact)
        if purpose is not None:
            trace.update(notice_purpose_span=purpose,status='renewal_request_purpose_refused',
                         intervened=True)
            result['answer']={'decision':'needs_review'}
            return result
    if old['status']!='source_relationship_missing':return result
    for fact in candidates:
        derived=support(text,fact)
        if derived is not None:
            trace.update(derived);trace.update(status='supported_post_initial_continuation',
                         intervened=False,supporting_fact_spans=[derived['fact_span']])
            result['answer']={'decision':'relevant'}
            break
    return result
