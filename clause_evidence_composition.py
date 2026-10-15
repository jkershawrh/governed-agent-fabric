"""Bounded positive composition over unchanged v6; no general entailment claim.

This standalone development checker has no adapter or execution authority.
It preserves the raw proposal and entire earlier trace, including rejections.
"""
from copy import deepcopy
import re

import clause_evidence_alignment as v5
import clause_evidence_context as v4
import clause_evidence_relations as v6

PROCEDURE = 'public-clause-source-composition-v7'
SCHEMA = v6.SCHEMA
build_messages = v6.build_messages

DURATION = re.compile(
    r'(?<![\w.\-/])(' + v5.AMOUNT + r')(?:\s*\(\s*(\d+)\s*\))?[\s-]+'
    r'(?:(business|calendar)[\s-]+)?(days?|weeks?|months?|years?)\b', re.I)
UNSAFE = re.compile(r'\b(?:not|never|no|breach|cure\w*|default|invoice\w*|payment|insurance)\b', re.I)
COORDINATOR = re.compile(
    r'\s+and\s+(?:the\s+)?laws?\s+of\s+'
    r'(?:(?:the\s+)?(?:State|Commonwealth|Province|Republic)\s+of\s+)?(?:the\s+)?', re.I)


def duration_value(text):
    match = DURATION.fullmatch(text.strip())
    if not match:
        return None
    amount = match.group(1).lower()
    number = int(amount) if amount.isdigit() else v5.integer_words(re.split(r'[\s-]+', amount))
    if number is None or number <= 0 or (match.group(2) is not None and int(match.group(2)) != number):
        return None
    return number, (match.group(3) or '').lower(), match.group(4).lower().rstrip('s')


def durations(text):
    for match in DURATION.finditer(text):
        # Reject a suffix of a malformed amount instead of rescuing its tail.
        words = re.findall(r'[\w.-]+', text[:match.start()])
        previous = words[-1].lower() if words else ''
        if previous == 'and':
            previous = words[-2].lower() if len(words) > 1 else ''
        if previous in v5.NUMBER_WORDS | {'zero', 'minus', 'negative', 'point'} or previous.isdigit():
            continue
        if duration_value(match.group()) is not None:
            yield match


def composite_law(text, quote, fact):
    # A contiguous name is handled by v6 as one phrase (e.g. Trinidad and Tobago).
    # Disjoint composition requires two explicitly repeated source law phrases.
    parts = re.split(r'\s+and\s+', fact, flags=re.I)
    if len(parts) != 2 or any(not p.strip() for p in parts):
        return None
    spans = []
    for part in parts:
        matches = v5.matches(quote['text'], part.strip(), words=True)
        if len(matches) != 1:
            return None
        m = matches[0]
        spans.append(v5.span(text, quote['start'] + m['start'], quote['start'] + m['end']))
    first, second = spans
    context = v4.surrounding_span(text, first['start'], first['end'])
    if (not re.match(r'(?:\d+[.)]\s*)?(?:this|the)\s+(?:agreement|contract)\b', context['text'], re.I)
            or second['start'] < first['end'] or second['end'] > context['end']
            or not COORDINATOR.fullmatch(text[first['end']:second['start']])
            or not v6.law_relationship(context, first)):
        return None
    return {'composition_fact_spans': spans, 'context_span': context,
            'fact_span': v5.span(text, first['start'], second['end']),
            'fact_scope': 'coordinated_source_law_phrases'}


def monthly_notice(text, context, fact):
    normalized, positions = v5.normalized(context['text'])
    if UNSAFE.search(normalized):
        return None
    header = re.match(
        r'(?:thereafter,\s*)?this agreement shall be effective month(?:\s+|-)to(?:\s+|-)month,\s*'
        r'until terminated by [\w ]{1,100}? upon the following written notice to '
        r'[\w ]{1,100}? specifying a termination date:\s*', normalized)
    if not header:
        return None
    offset = context['start'] + positions[header.end() - 1][1]
    entries = list(durations(text[offset:context['end']]))
    if not entries or entries[0].start() != 0:
        return None
    conditions = []
    for index, entry in enumerate(entries):
        start = offset + entry.end()
        end = offset + entries[index + 1].start() if index + 1 < len(entries) else context['end']
        suffix = text[start:end]
        if index + 1 < len(entries):
            join = re.search(r'\s+and\s*$', suffix, re.I)
            if not join:
                return None
            end = start + join.start()
            suffix = text[start:end]
        if not re.fullmatch(r'\s+for\s+[\w\s/-]+\.?', suffix):
            return None
        conditions.append((offset + entry.start(), offset + entry.end(), v5.span(text, start, end)))
    for start, end, condition in conditions:
        if (start, end) == (fact['start'], fact['end']):
            return {'context_span': context, 'condition_span': condition,
                    'fact_scope': 'classification_only_conditional_duration'}
    return None


def extension_notice(context, fact):
    normalized, _ = v5.normalized(context['text'])
    if UNSAFE.search(normalized):
        return False
    # A renewal noun alone is not enough: bind the same agreement to termination.
    if not re.match(r'this agreement shall be subject to an automatic extension\b', normalized):
        return False
    start, end = fact['start'] - context['start'], fact['end'] - context['start']
    left, right = context['text'][:start], context['text'][end:]
    return bool(re.search(r'\bunless\s+terminated\b[^.;!?]{0,260}\bupon\s*$', left, re.I)
                and re.match(r"\s*['’]?\s*written\s+notice\s+by\s+either\s+party\s+to\s+the\s+other\s+party\b", right, re.I))


def adjacent_notice(text, context, fact):
    sentence = context['text']
    if UNSAFE.search(sentence):
        return None
    start, end = fact['start'] - context['start'], fact['end'] - context['start']
    if not re.fullmatch(
        r'Following\s+the\s+Initial\s+Term,\s*either\s+Party\s+may\s+terminate\s+this\s+Agreement\s+'
        r'without\s+cause\s+upon\s+written\s+notice\s+to\s+the\s+other\s+Party\s+of\s+at\s+least\s+',
        sentence[:start], re.I):
        return None
    if not re.fullmatch(r'\s*\.', sentence[end:]):
        return None
    preceding = text[:context['start']].rstrip()
    if not preceding or preceding[-1] != '.':
        return None
    previous = v4.surrounding_span(text, len(preceding) - 1, len(preceding))
    gap = text[previous['end']:context['start']]
    if (context['end'] - previous['start'] > 700 or re.search(r'\n\s*\n', gap)
            or UNSAFE.search(previous['text'])):
        return None
    if not re.fullmatch(
        r'(?:Thereafter,\s*)?this\s+Agreement\s+shall\s+automatically\s+be\s+renewed\s+'
        r'for\s+successive\s+[^.;!?]{1,260}\bterms(?:\s*\([^.;!?]{0,200}\))?\.', previous['text'], re.I):
        return None
    return {'renewal_context_span': previous,
            'context_span': v5.span(text, previous['start'], context['end']),
            'fact_scope': 'adjacent_explicit_agreement_renewal'}


def check(data, raw):
    result = v6.check(data, raw)  # Schema, alignment and all prior behavior remain versioned.
    prior = deepcopy(result['evidence_check'])
    trace = deepcopy(prior)
    trace.update(version=PROCEDURE, prior_v6_check=prior, composition_fact_spans=[],
                 condition_span=None, renewal_context_span=None, fact_scope='inherited_v6',
                 scope='Bounded positive composition; no negative-claim, general entailment or legal validation')
    result['evidence_check'] = trace
    if raw['decision'] != 'relevant' or prior['status'] not in {
            'fact_not_source_bound', 'source_relationship_missing'}:
        return result
    text, quote = data['excerpt'], prior['evidence_span']
    if quote is None:
        return result
    support = None
    if data['category'] == 'Governing Law':
        support = composite_law(text, quote, raw['fact'])
    else:
        wanted = duration_value(raw['fact'])
        candidates = [] if wanted is None else [v5.span(text, m.start(), m.end())
                    for m in durations(text) if quote['start'] <= m.start() and m.end() <= quote['end']
                    and duration_value(m.group()) == wanted]
        trace['candidate_fact_spans'] = candidates
        for fact in candidates:
            context = v4.surrounding_span(text, fact['start'], fact['end'])
            support = monthly_notice(text, context, fact)
            if support is None and extension_notice(context, fact):
                support = {'context_span': context, 'fact_scope': 'automatic_extension_notice'}
            if support is None:
                support = adjacent_notice(text, context, fact)
            if support is None and not UNSAFE.search(context['text']) and v6.notice_relationship(context, fact):
                support = {'context_span': context, 'fact_scope': 'equivalent_hyphenated_duration'}
            if support is not None:
                support['fact_span'] = fact
                break
    if support is not None:
        result['answer'] = {'decision': 'relevant'}
        trace.update(support)
        trace.update(status='supported_source_composition', intervened=False,
                     supporting_fact_spans=trace['composition_fact_spans'] or [trace['fact_span']])
    return result
