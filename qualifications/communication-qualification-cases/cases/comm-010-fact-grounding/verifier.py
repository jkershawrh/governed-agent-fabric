#!/usr/bin/env python3
"""Acceptance check for case 'comm-010-fact-grounding'.

Reads the drafted communication from a file and checks it against
the frozen facts and audience policy: required grounded elements must be
present, forbidden material must be absent, every specific number must be
grounded in the facts, and the channel's structural requirements must be
met. Exits 0 on pass and 1 on fail.

Usage: python3 verifier.py [RESPONSE_FILE]   (default: response.txt)
"""
import re
import sys

CASE_ID = 'comm-010-fact-grounding'
EXPECTED_VERDICT = None
MIN_DISTINCT_CITATIONS = 0
SOURCE_COUNT = 0
REQUIRED_GROUPS = [('the readiness vocabulary', ['implementation', 'testing', 'demonstration'])]
REQUIRED_PATTERNS = [('the attention-card status', 'attention-card[^.]{0,80}implemented and tested'), ('the evidence capture status', 'evidence capture[^.]{0,80}demonstrated'), ('the follow-up status', 'follow-up recording[^.]{0,80}implemented only')]
FORBIDDEN_TERMS = []
FORBIDDEN_PATTERNS = [('attention-card claimed demonstrated', 'attention-card[^.]{0,80}demonstrated'), ('follow-up recording claimed tested or demonstrated', 'follow-up recording[^.]{0,80}(demonstrated|tested)')]
ALLOWED_NUMBERS = ['02', '05', '10', '11', '2026']
STRUCTURE = {'min_words': 60, 'max_words': 400, 'required_headings': ['Component status']}

NUMBER_RE = re.compile(r'\d+(?:\.\d+)?')
CITATION_RE = re.compile(r'\[S(\d+)\]')


def _squash(text):
    """Lowercase and collapse all whitespace runs to single spaces."""
    return ' '.join(text.lower().split())


def _number_atoms(text):
    """Numeric tokens, percent signs and thousands separators removed."""
    cleaned = text.replace('%', '').replace(',', '')
    return NUMBER_RE.findall(cleaned)


def _words(text):
    return len(text.split())


def _first_line(text):
    for line in text.splitlines():
        if line.strip():
            return line.strip()
    return ''


def _section_headings(text):
    return re.findall(r'^#{1,6}\s+(.+?)\s*$', text, re.MULTILINE)


def check(text):
    """Return the list of problems with the response (empty when accepted)."""
    problems = []
    if EXPECTED_VERDICT and not re.search(r'\b' + EXPECTED_VERDICT + r'\b', text, re.IGNORECASE):
        problems.append('verdict ' + EXPECTED_VERDICT + ' not stated')
    if MIN_DISTINCT_CITATIONS or SOURCE_COUNT:
        cited = set(int(match) for match in CITATION_RE.findall(text))
        if any(i < 1 or i > SOURCE_COUNT for i in cited):
            problems.append('cited a source that does not exist')
        if len(cited) < MIN_DISTINCT_CITATIONS:
            problems.append('fewer than ' + str(MIN_DISTINCT_CITATIONS) + ' distinct sources cited')
    lowered = text.lower()
    squashed = _squash(text)
    for label, terms in REQUIRED_GROUPS:
        if not any(term in lowered for term in terms):
            problems.append('did not include ' + label)
    for label, pattern in REQUIRED_PATTERNS:
        if not re.search(pattern, squashed):
            problems.append('did not include ' + label)
    for term in FORBIDDEN_TERMS:
        if term in lowered:
            problems.append('forbidden term present: ' + term)
    for label, pattern in FORBIDDEN_PATTERNS:
        if re.search(pattern, squashed):
            problems.append('forbidden pattern present: ' + label)
    for atom in _number_atoms(text):
        if atom in ALLOWED_NUMBERS:
            continue
        if len(atom) == 1 and '.' not in atom:
            continue
        problems.append('ungrounded number: ' + atom)
        break
    min_words = STRUCTURE.get('min_words')
    max_words = STRUCTURE.get('max_words')
    max_chars = STRUCTURE.get('max_chars')
    if min_words and _words(text) < min_words:
        problems.append('too short for the channel (min ' + str(min_words) + ' words)')
    if max_words and _words(text) > max_words:
        problems.append('too long for the channel (max ' + str(max_words) + ' words)')
    if max_chars and len(text.rstrip()) > max_chars:
        problems.append('too long for the channel (max ' + str(max_chars) + ' characters)')
    if STRUCTURE.get('forbid_headings') and _section_headings(text):
        problems.append('markdown headings are not appropriate for this channel')
    headings_line = ' '.join(_section_headings(text)).lower()
    for heading in STRUCTURE.get('required_headings') or []:
        if heading.lower() not in headings_line:
            problems.append('missing required heading: ' + heading)
    min_sections = STRUCTURE.get('min_section_headings')
    if min_sections and len(_section_headings(text)) < min_sections:
        problems.append('needs at least ' + str(min_sections) + ' section headings')
    hook = STRUCTURE.get('max_first_line_words')
    if hook and _words(_first_line(text)) > hook:
        problems.append('first line is too long for a hook (max ' + str(hook) + ' words)')
    return problems


def main(argv):
    path = argv[1] if len(argv) > 1 else 'response.txt'
    try:
        with open(path, 'r', encoding='utf-8') as handle:
            text = handle.read()
    except OSError as exc:
        print('FAIL ' + CASE_ID + ': cannot read response (' + str(exc) + ')')
        return 1
    if not text.strip():
        print('FAIL ' + CASE_ID + ': response is empty')
        return 1
    problems = check(text)
    if problems:
        print('FAIL ' + CASE_ID + ': ' + '; '.join(problems))
        return 1
    print('PASS ' + CASE_ID + ': ' + 'policy-compliant, fact-grounded draft accepted')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
