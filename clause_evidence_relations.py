"""Versioned, bounded relationship grammar with attributed source recovery.

This checks limited positive support, not general entailment or legal validity.
The v5 implementation and its trace are retained unchanged.
"""
from copy import deepcopy
import re

import clause_evidence_alignment as v5
import clause_evidence_context as v4

PROCEDURE = 'public-clause-source-relations-v6'
SCHEMA = v5.SCHEMA
build_messages = v5.build_messages

LAW_PREFIX = re.compile(
    r'\blaws?(?:\s*\([^)]{0,160}\))?'
    r'(?:\s+and\s+decisions\s+of\s+the\s+courts)?\s+of\s+'
    r'(?:(?:the\s+)?(?:State|Commonwealth|Province|Republic)\s+of\s+)?(?:the\s+)?$', re.I)
NOTICE_ANCHOR = re.compile(
    r'\b(?:renew\w*|non-\s*renew\w*|expir\w*)\b|'
    r'\b(?:automatically\s+(?:continue\w*|extend\w*)|extend\w*\s+automatically)\b', re.I)


def law_relationship(context, fact):
    text = context['text']
    start = fact['start'] - context['start']
    end = fact['end'] - context['start']
    left, right = text[:start], text[end:]
    prefix = LAW_PREFIX.search(left)
    suffix = re.match(r'\s+laws?\b', right, re.I)
    included = re.search(r'\blaws?$', fact['text'].strip(), re.I)
    if prefix:
        phrase_start, phrase_end = prefix.start(), end
    elif suffix:
        phrase_start, phrase_end = start, end + suffix.end()
    elif included and included.start() > 0:
        phrase_start, phrase_end = start, end
    else:
        return False
    before, after = text[:phrase_start], text[phrase_end:]
    # A positive predicate must actually bind this law phrase. Another law or
    # unrelated incorporation/payment clause cannot bridge the relationship.
    predicates = list(re.finditer(r'\b(?:governed|construed|interpreted)\b', before, re.I))
    if predicates:
        predicate = predicates[-1]
        lead = before[max(0, predicate.start() - 45):predicate.start()]
        bridge = before[predicate.end():]
        if (not re.search(r'\bnot\b|\bnever\b', lead, re.I)
                and len(bridge) <= 160
                and not re.search(r'\b(?:law|laws|incorporat\w*|invoice|payment|not|never)\b', bridge, re.I)
                and re.search(r'\b(?:by|with|under|to)\b', bridge, re.I)):
            return True
    # The law phrase can instead be the subject: "laws of X shall govern ...".
    contract = r'(?:(?:the|this)\s+)?(?:agreement|contract)\b'
    property_name = r'(?:construction|enforceability|interpretation|validity|enforcement)'
    object_phrase = (r'(?:(?:the\s+)?' + property_name + r'(?:\s+and\s+' + property_name
                     + r')*\s+of\s+)?' + contract)
    return bool(re.match(r'\s+(?:(?:shall|will)\s+)?(?:governs?\s+' + object_phrase
                         + r'|appl(?:y|ies)\s+to\s+' + contract + r')', after, re.I))


def notice_relationship(context, fact):
    text = context['text']
    if re.search(r'\bnot(?:\s+\w+){0,3}\s+(?:automatically|continue\w*|extend\w*)\b|'
                 r'\bnot\s+(?:require|need)\b|\bno\s+(?:(?:prior|written)\s+)?(?:notice|notification)\b|'
                 r'\b(?:notice|notification)\b.{0,30}\bnot\b.{0,20}\brequired\b', text, re.I):
        return False
    if v5.relationship(context, fact, True):
        return True
    if not NOTICE_ANCHOR.search(text):
        return False
    start, end = fact['start'] - context['start'], fact['end'] - context['start']
    left, right = text[:start], text[end:]
    verbs = list(re.finditer(r'\b(?:notify|notifies|notified)\b', left, re.I))
    if not verbs:
        return False
    verb = verbs[-1]
    lead, bridge = left[max(0, verb.start() - 35):verb.start()], left[verb.end():]
    if (re.search(r'\b(?:not|never)\b', lead, re.I) or len(bridge) > 180
            or re.search(r'\b(?:payment|invoice|cure|breach|default|not|never)\b', bridge, re.I)):
        return False
    return bool(re.match(r'\s*(?:in\s+advance|before\b|prior\b)', right, re.I))


def check(data, raw):
    result = v5.check(data, raw)
    prior = deepcopy(result['evidence_check'])
    trace = deepcopy(prior)
    trace.update(version=PROCEDURE, prior_v5_check=prior,
                 source_recovery_candidates=[], source_recovery_support=[],
                 scope='Bounded positive relationship grammar and explicitly attributed source recovery; not general semantic or negative-claim validation')
    result['evidence_check'] = trace
    if raw['decision'] != 'relevant' or prior['status'] not in {
            'supported_source_alignment', 'source_relationship_missing'}:
        return result
    text = data['excerpt']
    notice = data['category'] == 'Notice Period To Terminate Renewal'
    relation = notice_relationship if notice else law_relationship
    trace.update(fact_span=None, context_span=None, supporting_fact_spans=[],
                 status='source_relationship_missing', intervened=True)
    result['answer'] = {'decision': 'needs_review'}
    for fact in prior['candidate_fact_spans']:
        context = v4.surrounding_span(text, fact['start'], fact['end'])
        if relation(context, fact):
            trace['supporting_fact_spans'].append(fact)
            if trace['fact_span'] is None:
                trace.update(fact_span=fact, context_span=context)
    if trace['supporting_fact_spans']:
        result['answer'] = {'decision': 'relevant'}
        trace.update(status='supported_source_relationship', intervened=False)
        return result
    if not notice:
        return result
    # Recovery is a distinct source-based proposal. It does not validate the
    # rejected model quotation or silently replace the retained model evidence.
    for match in v5.DURATION.finditer(text):
        if v5.duration_value(match.group()) is None:
            continue
        fact = v5.span(text, match.start(), match.end())
        context = v4.surrounding_span(text, fact['start'], fact['end'])
        trace['source_recovery_candidates'].append(fact)
        if notice_relationship(context, fact):
            trace['source_recovery_support'].append({'fact_span': fact, 'context_span': context})
    if len(trace['source_recovery_support']) == 1:
        support = trace['source_recovery_support'][0]
        result['answer'] = {'decision': 'relevant'}
        trace.update(status='supported_source_recovery', intervened=False,
                     fact_span=support['fact_span'], context_span=support['context_span'],
                     evidence_span=support['context_span'])
    return result
