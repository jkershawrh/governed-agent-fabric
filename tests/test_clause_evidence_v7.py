"""Prospective behavioral controls for bounded composition, not general entailment."""
import copy
import hashlib
import io
import json
from pathlib import Path
import unittest
from unittest.mock import patch

import clause_evidence_composition as v7
import clause_evidence_relations as v6

NOTICE = 'Notice Period To Terminate Renewal'
ROOT = Path(__file__).resolve().parents[1]


def check(text, fact, category=NOTICE, quote=None):
    return v7.check({'category': category, 'excerpt': text},
                    {'decision': 'relevant', 'evidence': text if quote is None else quote, 'fact': fact})


def consumed():
    file = ROOT/'evidence/clause-evidence-v7/consumed-qualification-inputs.json'
    assert hashlib.sha256(file.read_bytes()).hexdigest() == '6f2ab4bac3770265c54b9102c58b7ec06ce52204f2c8e5dacd1e481f73564647'
    return {c['id']: c for c in json.loads(file.read_text())['cases']}


class CompositionTests(unittest.TestCase):
    def assert_decision(self, expected, text, fact, category=NOTICE, quote=None):
        result = check(text, fact, category, quote)
        self.assertEqual({'decision': expected}, result['answer'], (text, fact))
        return result

    def assert_spans(self, value, text):
        if isinstance(value, dict):
            if {'start', 'end', 'text'} <= set(value):
                self.assertLessEqual(0, value['start'])
                self.assertLess(value['start'], value['end'])
                self.assertLessEqual(value['end'], len(text))
                self.assertEqual(value['text'], text[value['start']:value['end']])
            for nested in value.values():
                self.assert_spans(nested, text)
        elif isinstance(value, list):
            for nested in value:
                self.assert_spans(nested, text)

    def test_both_coordinated_jurisdictions_are_source_bound(self):
        for text in (
            'This agreement is governed by the laws of California and the laws of Hong Kong.',
            'This agreement is governed by the laws of California and Hong Kong.'):
            r = self.assert_decision('relevant', text, 'California and Hong Kong', 'Governing Law')
            if 'and the laws' in text:
                self.assertEqual(['California', 'Hong Kong'], [s['text'] for s in r['evidence_check']['composition_fact_spans']])
            self.assert_spans(r['evidence_check'], text)

    def test_composition_rejects_missing_negated_alternative_and_unrelated_members(self):
        for text in (
            'This agreement is governed by the laws of California.',
            'This agreement is not governed by the laws of California and the laws of Hong Kong.',
            'This agreement is governed by the laws of California but not the laws of Hong Kong.',
            'This agreement is governed by the laws of California or the laws of Hong Kong.',
            'This agreement is governed by the laws of California, and the vendor is incorporated under the laws of Hong Kong.',
            'This agreement is governed by the laws of California. The laws of Hong Kong govern an unrelated policy.',
            'The vendor is incorporated under the laws of California and the laws of Hong Kong.'):
            self.assert_decision('needs_review', text, 'California and Hong Kong', 'Governing Law')

    def test_jurisdiction_names_with_conjunction_are_not_split_by_guess(self):
        text = 'This agreement is governed by the laws of Trinidad and Tobago.'
        r = self.assert_decision('relevant', text, 'Trinidad and Tobago', 'Governing Law')
        self.assertEqual('Trinidad and Tobago', r['evidence_check']['fact_span']['text'])
        self.assert_decision('needs_review', text, 'Trinidad and Tobago and Canada', 'Governing Law')

    def test_composed_laws_require_this_contract_as_the_governed_subject(self):
        for subject in ('An unrelated policy', 'The supplier\'s articles of incorporation'):
            text = subject+' are governed by the laws of California and the laws of Hong Kong.'
            self.assert_decision('needs_review', text, 'California and Hong Kong', 'Governing Law')

    def test_hyphenated_written_durations_preserve_source_text_and_qualifiers(self):
        for amount, fact in [('thirty-day', '30 days'), ('twenty-one-day', '21 days'),
                             ('thirty-business-day', '30 business days'),
                             ('thirty (30)-calendar-day', '30 calendar days')]:
            text = 'This agreement automatically renews unless either party provides a '+amount+' notice of written termination.'
            r = self.assert_decision('relevant', text, fact)
            self.assertEqual(amount, r['evidence_check']['fact_span']['text'])
            self.assert_spans(r['evidence_check'], text)

    def test_duration_equivalence_cannot_change_amount_unit_or_qualifier(self):
        text = 'This agreement automatically renews unless either party provides a thirty-business-day notice of written termination.'
        for fact in ('30 days', '30 calendar days', '30 business weeks', '3 business days', '30.0 business days'):
            self.assert_decision('needs_review', text, fact)
        for amount in ('thirty (31)-day', 'zero-day', '0-day', '-30-day', '1.30-day',
                       'six seven-day', 'zero thirty-day', 'thirty', 'thirty-point-five-day'):
            changed = text.replace('thirty-business-day', amount)
            self.assert_decision('needs_review', changed, '30 days')

    def test_duration_parser_independently_rejects_malformed_values(self):
        for value, expected in [('thirty-day', (30, '', 'day')),
                                ('twenty-one-business-days', (21, 'business', 'day')),
                                ('one hundred and twenty (120)-calendar-days', (120, 'calendar', 'day'))]:
            self.assertEqual(expected, v7.duration_value(value))
        for value in ('thirty (31)-day', 'six seven-day', 'zero-day', '-30-day', '1.30-day',
                      'thirty-point-five-day', 'thirty', '30 working days'):
            self.assertIsNone(v7.duration_value(value), value)

    def test_quote_cannot_hide_malformed_amount_prefix(self):
        for amount in ('zero thirty-day', 'zero 30-day', 'twenty and 30-day'):
            text = 'This agreement automatically renews unless a party gives a '+amount+' notice.'
            quote = ('thirty-day' if 'thirty' in amount else '30-day')+' notice'
            self.assert_decision('needs_review', text, '30 days', quote=quote)

    def test_hyphenated_duration_still_needs_renewal_notice_support(self):
        for text in (
            'Either party may terminate with a thirty-day notice of written termination.',
            'This agreement does not automatically renew unless a party provides a thirty-day notice.',
            'This agreement automatically renews. The invoice has a thirty-day payment period.',
            'This agreement automatically renews unless a breach has a thirty-day cure period.'):
            self.assert_decision('needs_review', text, '30 days')

    def test_conditional_monthly_notice_retains_each_source_condition(self):
        text = ('Thereafter, this agreement shall be effective month to month, until terminated by either party '
                'upon the following written notice to the other specifying a termination date: sixty (60) days '
                'for interruptible service under Schedule ITS and 180 days for firm service under Schedule FTS.')
        for fact, condition in [('60 days', 'interruptible service'), ('180 days', 'firm service')]:
            r = self.assert_decision('relevant', text, fact)
            self.assertIn(condition, r['evidence_check']['condition_span']['text'])
            self.assertEqual('classification_only_conditional_duration', r['evidence_check']['fact_scope'])
            self.assert_spans(r['evidence_check'], text)

    def test_monthly_and_notice_words_cannot_bind_unrelated_or_negated_durations(self):
        base = ('Thereafter, this agreement shall be effective month to month, until terminated by either party '
                'upon the following written notice to the other specifying a termination date: 60 days for service.')
        for text in (base.replace('shall be effective', 'shall not be effective'),
                     base.replace('until terminated', 'until not terminated'),
                     base.replace('written notice', 'invoice payment notice'),
                     base.replace('termination date:', 'termination date: invoices payable within'),
                     base.replace('month to month', 'indefinitely'),
                     'The billing cycle is month to month. Either party may terminate on 60 days written notice.'):
            self.assert_decision('needs_review', text, '60 days')

    def test_automatic_extension_binds_enumerated_termination_condition(self):
        text = ('This agreement shall be subject to an automatic extension for consecutive one-year periods '
                'thereafter, unless terminated (i) in accordance with its terms or (ii) upon thirty (30) days\' '
                'written notice by either party to the other party.')
        self.assert_decision('relevant', text, '30 days')

    def test_automatic_extension_does_not_bind_breach_payment_or_another_subject(self):
        forms = (
            'This agreement is not subject to an automatic extension unless terminated upon 30 days written notice.',
            'This agreement has an automatic extension. Breach allows termination upon 30 days written notice.',
            'This agreement has an automatic extension unless a breach is uncured after 30 days written notice.',
            'The insurance policy has an automatic extension unless terminated upon 30 days written notice.',
            'This agreement has an automatic extension unless an invoice is paid upon 30 days written notice.')
        for text in forms:
            self.assert_decision('needs_review', text, '30 days')

    def test_adjacent_sentences_bind_same_agreement_with_exact_context(self):
        before = 'Thereafter, this Agreement shall automatically be renewed for successive one-year terms.'
        after = 'Following the Initial Term, either Party may terminate this Agreement without cause upon written notice to the other Party of at least 3 months.'
        text = before+' '+after
        r = self.assert_decision('relevant', text, '3 months', quote=after)
        self.assertEqual(text, r['evidence_check']['context_span']['text'])
        self.assertEqual(before, r['evidence_check']['renewal_context_span']['text'])
        self.assert_spans(r['evidence_check'], text)

    def test_adjacent_context_rejects_wrong_subject_intervening_text_and_other_durations(self):
        before = 'Thereafter, this Agreement shall automatically be renewed for successive one-year terms.'
        after = 'Following the Initial Term, either Party may terminate this Agreement without cause upon written notice to the other Party of at least 3 months.'
        for text in (before.replace('this Agreement', 'an insurance policy')+' '+after,
                     before.replace('shall automatically', 'shall not automatically')+' '+after,
                     before+' '+after.replace('this Agreement', 'another contract'),
                     before+' Invoices are due monthly. '+after,
                     before+'\n\n'+after,
                     before+' '+after.replace('without cause', 'for breach'),
                     before+' '+after.replace('of at least', 'of invoice payment due in'),
                     before.replace('one-year terms', 'one-year terms ('+'x'*700+')')+' '+after):
            self.assert_decision('needs_review', text, '3 months', quote=after if after in text else text)
        text = before+' '+after+' A breach must be cured within 30 days.'
        self.assert_decision('needs_review', text, '30 days', quote='A breach must be cured within 30 days.')

    def test_unsupported_positive_does_not_become_a_negative_conclusion(self):
        text = 'This agreement remains in effect until terminated by either party upon 30 days prior written notice.'
        self.assert_decision('needs_review', text, '30 days')

    def test_contract_missing_ambiguous_and_nonpositive_responses(self):
        text = 'This agreement automatically renews unless a party gives a thirty-day notice.'
        self.assert_decision('needs_review', text, '30 days', quote='fabricated thirty-day notice')
        self.assert_decision('needs_review', text+' '+text, '30 days', quote=text)
        for fact in (None, '[REDACTED]', '30'):
            self.assert_decision('needs_review', text, fact)
        data = {'category': NOTICE, 'excerpt': text}
        for decision in ('needs_review', 'irrelevant'):
            raw = {'decision': decision, 'evidence': None, 'fact': None}
            r = v7.check(data, raw)
            self.assertEqual({'decision': decision}, r['answer'])
            self.assertEqual(raw, r['model_evidence'])
        with self.assertRaises(ValueError):
            v7.check(data, {'decision': 'relevant'})
        with self.assertRaises(ValueError):
            v7.check(dict(data, reference={'decision': 'relevant'}),
                     {'decision': 'relevant', 'evidence': text, 'fact': '30 days'})

    def test_six_consumed_failures_and_beneficial_intervention_with_unchanged_trace(self):
        cases = consumed()
        rows = [json.loads(s) for s in (ROOT/'evidence/fresh-clause-qualification-v2/results/trials.jsonl').read_text().splitlines()]
        failed = {'CUAD-051287b18ebaac14', 'CUAD-1e2ff3ce5cee6a26', 'CUAD-230e6c3cbd2f58c1',
                  'CUAD-2e9009f40cb6a149', 'CUAD-35a0527f52fb79fc', 'CUAD-3b7cf8db1190e132'}
        count = 0
        for row in rows:
            if row['workload_id'] != 'model-v6' or row['case_id'] not in failed | {'CUAD-2953b446ce68501f'}:
                continue
            count += 1
            case = cases[row['case_id']]
            data, raw = copy.deepcopy(case['input']), copy.deepcopy(row['model_evidence'])
            r = v7.check(data, raw)
            with self.subTest(case=row['case_id']):
                expected = {'decision': 'needs_review'} if row['case_id'] == 'CUAD-230e6c3cbd2f58c1' else case['reference']
                self.assertEqual(expected, r['answer'])
                self.assertEqual(raw, row['model_evidence'])
                self.assertEqual(data, case['input'])
                self.assertEqual(raw, r['model_evidence'])
                self.assertEqual(row['raw_model_answer'], r['raw_model_answer'])
                self.assertEqual(v6.check(data, raw)['evidence_check'], r['evidence_check']['prior_v6_check'])
                self.assertEqual(r, v7.check(data, raw))
                self.assertFalse(r['authorizes_execution'])
                self.assert_spans(r['evidence_check'], data['excerpt'])
        self.assertEqual(7, count)

    def test_earlier_v6_controls_also_pass_against_candidate(self):
        import test_clause_evidence_v6 as controls
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(controls.SourceRelationshipTests)
        output = io.StringIO()
        with patch.object(controls, 'v6', v7):
            result = unittest.TextTestRunner(stream=output).run(suite)
        self.assertEqual(9, result.testsRun)
        self.assertTrue(result.wasSuccessful(), output.getvalue())


if __name__ == '__main__':
    unittest.main()
