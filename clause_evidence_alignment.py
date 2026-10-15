"""Explicit source alignment, retaining raw evidence and exact source spans.

These bounded lexical checks are not general semantic or legal validation.
"""
from copy import deepcopy
import re
import clause_evidence as v3
import clause_evidence_context as v4

PROCEDURE = 'public-clause-source-alignment-v5'
ADAPTER = 'litellm-clause-source-alignment'
SCHEMA = v3.SCHEMA
build_messages = v3.build_messages


def normalized(text):
    """Case/whitespace comparison with a map back to original character spans."""
    chars, positions = [], []
    i = 0
    while i < len(text):
        start = i
        if text[i].isspace():
            while i < len(text) and text[i].isspace():
                i += 1
            join_hyphen = (len(chars) >= 2 and chars[-1] == '-' and chars[-2].isalpha()
                           and i < len(text) and text[i].isalpha())
            if not join_hyphen:
                chars.append(' ')
                positions.append((start, i))
        else:
            for char in text[i].casefold():
                chars.append(char)
                positions.append((i, i + 1))
            i += 1
    return ''.join(chars), positions


def span(text, start, end):
    return {'start': start, 'end': end, 'text': text[start:end]}


def matches(text, needle, *, words=False):
    haystack, positions = normalized(text)
    target, _ = normalized(needle)
    if not target:
        return []
    found, offset = [], 0
    while True:
        at = haystack.find(target, offset)
        if at < 0:
            return found
        end = at + len(target)
        bounded = not words or ((at == 0 or not haystack[at - 1].isalnum())
                                and (end == len(haystack) or not haystack[end].isalnum()))
        if bounded:
            found.append(span(text, positions[at][0], positions[end - 1][1]))
        offset = at + 1


def align_quote(text, quote):
    found = matches(text, quote)
    if len(found) == 1:
        exact = found[0]['text'] == quote
        return found[0], {'mode': 'literal' if exact else 'normalized', 'omitted_model_prefix': ''}
    if found:
        return None, {'mode': 'ambiguous', 'omitted_model_prefix': ''}
    # A partial anchor must remain substantial and independently support its fact.
    for m in re.finditer(r'\S+', quote):
        if m.start() == 0:
            continue
        suffix = quote[m.start():]
        if len(re.findall(r'\b\w+\b', suffix)) < 12:
            break
        found = matches(text, suffix)
        if len(found) == 1:
            return found[0], {'mode': 'suffix_anchor', 'omitted_model_prefix': quote[:m.start()]}
        if found:
            return None, {'mode': 'ambiguous', 'omitted_model_prefix': ''}
    return None, {'mode': 'unmatched', 'omitted_model_prefix': ''}


SMALL = dict(zip('one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split(), range(1, 20)))
TENS = dict(zip('twenty thirty forty fifty sixty seventy eighty ninety'.split(), range(20, 100, 10)))
NUMBER_WORDS = set(SMALL) | set(TENS) | {'hundred', 'thousand', 'and'}
WORD = '(?:' + '|'.join(sorted(NUMBER_WORDS, key=lambda s: (-len(s), s))) + ')'
AMOUNT = r'(?:\d+|' + WORD + r'(?:[\s-]+' + WORD + r'){0,11})'
DURATION = re.compile(r'(?<![\w.\-/])(' + AMOUNT + r')(?:\s*\(\s*(\d+)\s*\))?\s+(?:(business|calendar)\s+)?(days?|weeks?|months?|years?)\b', re.I)


def integer_words(words):
    if len(words) == 1:
        return SMALL.get(words[0], TENS.get(words[0]))
    if len(words) == 2 and words[0] in TENS and words[1] in SMALL and SMALL[words[1]] < 10:
        return TENS[words[0]] + SMALL[words[1]]
    if 'thousand' in words and words.count('thousand') == 1:
        at = words.index('thousand')
        high = integer_words(words[:at])
        rest = words[at + 1:]
        if rest[:1] == ['and']:
            rest = rest[1:]
        low = integer_words(rest) if rest else 0
        if high is not None and low is not None and 0 < high < 1000 and low < 1000:
            return high * 1000 + low
    if len(words) >= 2 and words[0] in SMALL and SMALL[words[0]] < 10 and words[1] == 'hundred':
        rest = words[2:]
        if rest[:1] == ['and']:
            rest = rest[1:]
        low = integer_words(rest) if rest else 0
        if low is not None and low < 100:
            return SMALL[words[0]] * 100 + low
    return None


def duration_value(text):
    m = DURATION.fullmatch(text.strip())
    if not m:
        return None
    amount = m.group(1).lower()
    number = int(amount) if amount.isdigit() else integer_words(re.split(r'[\s-]+', amount))
    if number is None or number <= 0 or (m.group(2) is not None and int(m.group(2)) != number):
        return None
    return number, (m.group(3) or '').lower(), m.group(4).lower().rstrip('s')


def fact_spans(text, quote_span, fact, notice):
    if notice:
        wanted = duration_value(fact)
        if wanted is None:
            return []
        return [span(text, quote_span['start'] + m.start(), quote_span['start'] + m.end())
                for m in DURATION.finditer(quote_span['text']) if duration_value(m.group()) == wanted]
    return [span(text, quote_span['start'] + p['start'], quote_span['start'] + p['end'])
            for p in matches(quote_span['text'], fact, words=True)]


def relationship(context, fact, notice):
    text = context['text']
    start, end = fact['start'] - context['start'], fact['end'] - context['start']
    left, right = text[:start], text[end:]
    if notice:
        if re.search(r'\bnot(?:\s+\w+){0,3}\s+(?:automatically|continue\w*|extend\w*)\b|\bnot\s+(?:require|need)\b|\bno\s+(?:(?:prior|written)\s+)?(?:notice|notification)\b|\b(?:notice|notification)\b.{0,30}\bnot\b.{0,20}\brequired\b', text, re.I):
            return False
        anchor = r'\b(?:renew\w*|non-\s*renew\w*|expir\w*)\b|\bautomatically\s+(?:continue\w*|extend\w*)\b'
        if not re.search(anchor, text, re.I):
            return False
        if re.match(r"\s*['’]?\s*(?:(?:advance|prior|written)\s+){0,3}(?:notice|notification)\b", right, re.I):
            return True
        notices = list(re.finditer(r'\b(?:notice|notification)\b', left, re.I))
        if not notices:
            return False
        between = left[notices[-1].end():]
        if len(between) > 180 or re.search(r'\b(?:payment|invoice|cure|breach|default)\b', between, re.I):
            return False
        return bool(re.match(r'\s*(?:in\s+advance|before|prior\b)', right, re.I))
    if re.search(r'\bnot(?:\s+\w+){0,3}\s+(?:govern\w*|constru\w*|interpret\w*)\b|\bnot\b.{0,40}\blaws?\b', left, re.I):
        return False
    if not re.search(r'govern\w*|constru\w*|interpret\w*', left, re.I):
        return False
    return bool(re.search(r'laws?\s+of\s+(?:(?:the\s+)?(?:State|Commonwealth|Province|Republic)\s+of\s+)?(?:the\s+)?$', left, re.I)
                or re.match(r'\s+law\b', right, re.I))


def check(data, raw):
    result = v4.check(data, raw)
    prior = deepcopy(result['evidence_check'])
    trace = {'version': PROCEDURE, 'input_sha256': prior['input_sha256'],
             'status': 'not_positive_support_checked', 'intervened': False,
             'evidence_span': None, 'fact_span': None, 'context_span': None,
             'alignment': None, 'candidate_fact_spans': [], 'supporting_fact_spans': [],
             'prior_v4_check': prior,
             'scope': 'Declared source alignment and bounded relationship checks; no full semantic, negative-claim or legal validation'}
    result['evidence_check'] = trace
    if raw['decision'] != 'relevant':
        return result
    result['answer'] = {'decision': 'needs_review'}
    trace['intervened'] = True
    quote, fact, text = raw['evidence'], raw['fact'], data['excerpt']
    if quote is None or fact is None:
        trace['status'] = 'missing_evidence_or_fact'
        return result
    if re.search(r'\[|\]|\*{2,}|redact|omitted', fact, re.I) or fact.lower().strip() in {'law', 'laws', 'applicable law', 'applicable laws', 'state', 'country', 'jurisdiction'}:
        trace['status'] = 'missing_or_redacted_fact'
        return result
    quote_span, alignment = align_quote(text, quote)
    trace.update(evidence_span=quote_span, alignment=alignment)
    if quote_span is None:
        trace['status'] = 'evidence_not_unique_source_alignment'
        return result
    notice = data['category'] == 'Notice Period To Terminate Renewal'
    candidates = fact_spans(text, quote_span, fact, notice)
    trace['candidate_fact_spans'] = candidates
    for candidate in candidates:
        context = v4.surrounding_span(text, candidate['start'], candidate['end'])
        if relationship(context, candidate, notice):
            trace['supporting_fact_spans'].append(candidate)
            if trace['fact_span'] is None:
                trace.update(fact_span=candidate, context_span=context)
    if not trace['supporting_fact_spans']:
        trace['status'] = 'fact_not_source_bound' if not candidates else 'source_relationship_missing'
        return result
    result['answer'] = {'decision': 'relevant'}
    trace.update(status='supported_source_alignment', intervened=False)
    return result


def plan_for(case, profile):
    plan = v4.plan_for(case, profile)
    plan['id'] = 'clause-evidence-v5-' + case['id']
    plan['workloads'][0]['id'] = 'baseline-v5'
    model = plan['workloads'][1]
    model.update(id='model-v5', procedure_revision=PROCEDURE, adapter=ADAPTER)
    model['candidates'][0]['id'] = profile['id'] + '-v5'
    return plan
