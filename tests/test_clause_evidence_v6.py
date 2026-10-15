import copy
import json
from pathlib import Path
import unittest

import clause_decision as clause
import clause_requirements as requirements
import clause_evidence_alignment as v5
import clause_evidence_relations as v6

NOTICE = 'Notice Period To Terminate Renewal'


def check(text, fact, category='Governing Law', quote=None):
    return v6.check({'category': category, 'excerpt': text},
                    {'decision': 'relevant', 'fact': fact, 'evidence': text if quote is None else quote})


class SourceRelationshipTests(unittest.TestCase):
    def test_governing_predicate_before_and_after_exact_jurisdiction(self):
        forms = [
            ('The laws of California shall govern the construction of the Agreement.', 'California'),
            ('The laws of the Federal Republic of Germany shall apply to the Agreement.', 'Federal Republic of Germany'),
            ('This agreement is governed by PRC Laws.', 'PRC'),
            ('This Agreement is governed by and construed in accordance with English law.', 'English law'),
            ('This agreement shall be governed by and subject to the internal laws (exclusive of the conflicts of law provisions) and decisions of the courts of the State of Illinois.', 'Illinois')]
        for text, fact in forms:
            with self.subTest(text=text):
                self.assertEqual({'decision': 'relevant'}, check(text, fact)['answer'])

    def test_negation_and_unrelated_law_cannot_support_a_positive(self):
        forms = [
            ('The laws of California shall not govern the Agreement.', 'California'),
            ('The laws of Germany shall not apply to the Agreement.', 'Germany'),
            ('This agreement is not governed by PRC Laws.', 'PRC'),
            ('This agreement shall not be construed in accordance with English law.', 'English law'),
            ('A company incorporated under the laws of Oregon signs this agreement.', 'Oregon'),
            ('This agreement is governed by Texas law, while the supplier is incorporated under Oregon law.', 'Oregon'),
            ('This agreement is governed by Texas law. Oregon law is discussed in an invoice.', 'Oregon'),
            ('The parties discussed whether California law might apply.', 'California')]
        for text, fact in forms:
            with self.subTest(text=text):
                self.assertEqual({'decision': 'needs_review'}, check(text, fact)['answer'])

    def test_notification_verb_binds_the_duration_to_renewal(self):
        text = 'This Agreement will extend automatically for monthly periods unless either party notifies the other party in writing at least thirty (30) days before the expiration of the current term.'
        self.assertEqual({'decision': 'relevant'}, check(text, '30 days', NOTICE)['answer'])
        for changed in (text.replace('notifies', 'does not notify'),
                        text.replace('in writing', 'of payment of an invoice'),
                        'The party notifies the supplier of a breach thirty (30) days before expiration.'):
            self.assertEqual({'decision': 'needs_review'}, check(changed, '30 days', NOTICE)['answer'])

    def test_reverse_law_predicate_requires_a_contract_object(self):
        for text in ('California law governs an unrelated employment policy.',
                     'The laws of California govern invoices, and this agreement mentions that fact.'):
            self.assertEqual({'decision': 'needs_review'}, check(text, 'California')['answer'])

    def test_active_notification_cannot_override_negated_renewal(self):
        text = 'This agreement will not extend automatically unless either party notifies the other thirty days before expiration.'
        self.assertEqual({'decision': 'needs_review'}, check(text, 'thirty days', NOTICE)['answer'])

    def test_wrong_termination_quote_retained_separately_from_source_recovery(self):
        good = 'This agreement renews unless either party notifies the other thirty (30) days before expiration.'
        wrong = 'Either party may terminate at any time with one hundred eighty (180) days written notice.'
        text = good + ' ' + wrong
        r = check(text, '180 days', NOTICE, wrong)
        self.assertEqual({'decision': 'relevant'}, r['answer'])
        trace = r['evidence_check']
        self.assertEqual('supported_source_recovery', trace['status'])
        self.assertEqual('thirty (30) days', trace['fact_span']['text'])
        self.assertEqual(wrong, r['model_evidence']['evidence'])
        self.assertEqual('180 days', r['model_evidence']['fact'])
        self.assertEqual('source_relationship_missing', trace['prior_v5_check']['status'])
        for name in ('evidence_span', 'fact_span', 'context_span'):
            span = trace[name]
            self.assertEqual(span['text'], text[span['start']:span['end']])
        self.assertEqual(good, trace['evidence_span']['text'])

    def test_recovery_requires_one_supported_source_occurrence(self):
        wrong = 'Either party may terminate at any time with 180 days written notice.'
        good = 'This agreement renews unless a party gives notice 30 days before expiry.'
        for text in (wrong, good + ' ' + good + ' ' + wrong,
                     'Invoices are payable in 30 days. ' + wrong,
                     'Renewal requires notice 30 prior to expiry. ' + wrong):
            self.assertEqual({'decision': 'needs_review'}, check(text, '180 days', NOTICE, wrong)['answer'])
        # An unsupported fabrication cannot trigger evidence replacement.
        self.assertEqual({'decision': 'needs_review'}, check(good, '180 days', NOTICE, wrong)['answer'])

    def test_absent_units_qualifiers_nonpositive_and_malformed_remain_unchanged(self):
        text = 'Renewal requires notice 30 business days before expiry.'
        self.assertEqual({'decision': 'needs_review'}, check(text, '30 days', NOTICE)['answer'])
        data = {'category': NOTICE, 'excerpt': text}
        for decision in ('irrelevant', 'needs_review'):
            raw = {'decision': decision, 'fact': None, 'evidence': None}
            r = v6.check(data, raw)
            self.assertEqual({'decision': decision}, r['answer'])
            self.assertEqual(raw, r['model_evidence'])
        with self.assertRaises(ValueError):
            v6.check(data, {'decision': 'relevant'})

    def test_all_89_exposed_responses_with_unchanged_references(self):
        refs = clause.load_references()['cohorts']
        cases = {c['id']: c for c in requirements.load_authored() + refs['qualification40'] + refs['confirmation40']}
        files = [('evidence/clause-evidence-v5/probe-results/trials.jsonl', 9),
                 ('evidence/clause-evidence-v5/qualification-results/trials.jsonl', 40),
                 ('evidence/clause-confirmation-v1/results/trials.jsonl', 40)]
        count = 0
        for name, expected in files:
            rows = [json.loads(s) for s in Path(name).read_text().splitlines()]
            rows = [r for r in rows if r['workload_id'] == 'model-v5']
            self.assertEqual(expected, len(rows))
            for row in rows:
                count += 1
                case = cases[row['case_id']]
                original = copy.deepcopy(row['model_evidence'])
                result = v6.check(case['input'], original)
                with self.subTest(case=row['case_id']):
                    self.assertEqual(case['reference'], result['answer'])
                    self.assertEqual(original, row['model_evidence'])
                    self.assertEqual(original, result['model_evidence'])
                    self.assertEqual(v5.check(case['input'], original)['evidence_check'], result['evidence_check']['prior_v5_check'])
        self.assertEqual(89, count)


if __name__ == '__main__':
    unittest.main()
