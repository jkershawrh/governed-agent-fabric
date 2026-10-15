import copy
import json
from pathlib import Path
import unittest
from unittest.mock import patch
import clause_decision as clause
import clause_requirements as requirements
import clause_evidence as v3
import clause_evidence_alignment as v5
import workload_pipeline as pipeline
import proxy_inference
from industry_emulator import candidate_case
from scripts import run_clause_evidence_v3 as runner


def check(text, quote, fact, category='Governing Law'):
    return v5.check({'category': category, 'excerpt': text},
                    {'decision': 'relevant', 'evidence': quote, 'fact': fact})


NOTICE = 'Notice Period To Terminate Renewal'


class SourceAlignmentTests(unittest.TestCase):
    def assert_source_spans(self, result, text):
        trace = result['evidence_check']
        for name in ('evidence_span', 'fact_span', 'context_span'):
            span = trace.get(name)
            if span:
                self.assertEqual(span['text'], text[span['start']:span['end']], name)

    def test_case_whitespace_and_word_hyphen_preserve_source_offsets(self):
        text = 'This AGREEMENT is governed by the laws of\n  GEORGIA.'
        r = check(text, 'This agreement is governed by the laws of Georgia.', 'Georgia')
        self.assertEqual({'decision': 'relevant'}, r['answer'])
        self.assert_source_spans(r, text)
        self.assertEqual('GEORGIA', r['evidence_check']['fact_span']['text'])
        text = 'Notice of non- renewal must be given one year before expiry.'
        r = check(text, 'Notice of non-renewal must be given one year before expiry.', 'one year', NOTICE)
        self.assertEqual({'decision': 'relevant'}, r['answer'])
        self.assert_source_spans(r, text)

    def test_repeated_jurisdiction_uses_the_supporting_occurrence(self):
        text = 'A Florida company enters this agreement, which shall be governed by the laws of Florida.'
        r = check(text, text, 'Florida')
        self.assertEqual({'decision': 'relevant'}, r['answer'])
        self.assertEqual(text.rindex('Florida'), r['evidence_check']['fact_span']['start'])
        self.assert_source_spans(r, text)
        self.assertEqual({'decision': 'needs_review'}, check('Texas law applies. Texas law applies.', 'Texas', 'Texas')['answer'])

    def test_equivalent_notice_amount_keeps_literal_fact_and_rejects_changes(self):
        text = 'This agreement renews unless written notice is given sixty (60) days before expiry.'
        r = check(text, text, '60 days', NOTICE)
        self.assertEqual({'decision': 'relevant'}, r['answer'])
        self.assertEqual('sixty (60) days', r['evidence_check']['fact_span']['text'])
        self.assert_source_spans(r, text)
        for fact in ('6 days', '61 days', '60 weeks', '60 business days', 'sixty (61) days'):
            self.assertEqual({'decision': 'needs_review'}, check(text, text, fact, NOTICE)['answer'], fact)
        for amount in ('sixty (61) days', 'sixty', 'six seven days'):
            changed = text.replace('sixty (60) days', amount)
            self.assertEqual({'decision': 'needs_review'}, check(changed, changed, '60 days', NOTICE)['answer'], amount)

    def test_missing_units_cannot_be_borrowed_from_other_clauses(self):
        text = 'Invoices are due in 7 days. Notice of non-renewal is required at least 120 prior to expiry.'
        for quote, fact in [(text, '120 days'), ('7 days', '7 days'), (text, '7 days')]:
            self.assertEqual({'decision': 'needs_review'}, check(text, quote, fact, NOTICE)['answer'])
        text = 'Renewal requires notice 30 business days before expiry.'
        self.assertEqual({'decision': 'needs_review'}, check(text, text, '30 days', NOTICE)['answer'])

    def test_written_notification_binds_duration_but_invoice_notification_does_not(self):
        text = 'The agreement renews unless a party gives written notification to the other party at least six (6) weeks prior to the renewal date.'
        self.assertEqual({'decision': 'relevant'}, check(text, text, '6 weeks', NOTICE)['answer'])
        text = 'The agreement renews, and notification of an invoice is payable within six (6) weeks prior to renewal.'
        self.assertEqual({'decision': 'needs_review'}, check(text, text, '6 weeks', NOTICE)['answer'])

    def test_right_not_to_renew_is_positive_but_no_notice_requirement_is_not(self):
        text = 'The supplier has the right not to renew this agreement by providing written notice at least sixty (60) days prior to the end of the term.'
        self.assertEqual({'decision': 'relevant'}, check(text, text, '60 days', NOTICE)['answer'])
        text = 'Non-renewal does not require sixty (60) days prior written notice.'
        self.assertEqual({'decision': 'needs_review'}, check(text, text, '60 days', NOTICE)['answer'])

    def test_partial_quote_recovery_keeps_full_source_and_omitted_prefix(self):
        text = 'This agreement and all transactions pursuant -------- hereto and all rights of both parties shall be governed by the laws of Oregon, without regard to conflicts of law.'
        quote = text.replace(' --------', '')
        r = check(text, quote, 'Oregon')
        self.assertEqual({'decision': 'relevant'}, r['answer'])
        self.assertEqual('suffix_anchor', r['evidence_check']['alignment']['mode'])
        self.assertTrue(r['evidence_check']['alignment']['omitted_model_prefix'])
        self.assertIn('--------', r['evidence_check']['context_span']['text'])
        self.assertEqual(quote, r['model_evidence']['evidence'])
        self.assert_source_spans(r, text)
        self.assertEqual({'decision': 'needs_review'}, check(text, 'Made up words Oregon', 'Oregon')['answer'])

    def test_partial_quote_does_not_erase_negation_or_accept_an_unrelated_fact(self):
        text = 'This agreement shall not be governed by the laws of Oregon, without regard to the location of the parties.'
        quote = text.replace(' not', '')
        self.assertEqual({'decision': 'needs_review'}, check(text, quote, 'Oregon')['answer'])
        text = 'The vendor is incorporated in Oregon. This agreement is governed by Texas law.'
        self.assertEqual({'decision': 'needs_review'}, check(text, text, 'Oregon')['answer'])
        self.assertEqual({'decision': 'needs_review'}, check(text, text, 'Arkansas')['answer'])

    def test_automatic_continuation_support_is_not_general_termination(self):
        text = 'Thereafter, this agreement shall automatically continue in effect until either party gives six (6) months prior written notice of termination.'
        r = check(text, 'six (6) months prior written notice of termination', '6 months', NOTICE)
        self.assertEqual({'decision': 'relevant'}, r['answer'])
        self.assert_source_spans(r, text)
        for changed in ('Either party may terminate after six (6) months prior written notice.',
                        'This agreement automatically continues. Breach may be cured within six (6) months.',
                        'The agreement will not automatically continue after six (6) months prior written notice.'):
            self.assertEqual({'decision': 'needs_review'}, check(changed, changed, '6 months', NOTICE)['answer'])

    def test_absent_ambiguous_malformed_and_nonpositive_outputs_remain_visible(self):
        data = {'category': 'Governing Law', 'excerpt': 'This agreement is governed by Texas law.'}
        for decision in ('irrelevant', 'needs_review'):
            raw = {'decision': decision, 'evidence': None, 'fact': None}
            r = v5.check(data, raw)
            self.assertEqual({'decision': decision}, r['answer'])
            self.assertEqual(raw, r['model_evidence'])
        for quote, fact in [(None, 'Texas'), (data['excerpt'], None), (data['excerpt'], 'law')]:
            self.assertEqual({'decision': 'needs_review'}, check(data['excerpt'], quote, fact)['answer'])
        with self.assertRaises(ValueError):
            v5.check(data, {'decision': 'relevant'})

    def test_replay_all_49_exposed_responses_without_new_calls_or_raw_changes(self):
        cases = {c['id']: c for c in requirements.load_authored() + clause.load_references()['cohorts']['qualification40']}
        count = 0
        for phase in ('probe', 'qualification'):
            rows = [json.loads(s) for s in Path('evidence/clause-evidence-v4/' + phase + '-results/trials.jsonl').read_text().splitlines()]
            for row in rows:
                if row['workload_id'] != 'model-v4':
                    continue
                count += 1
                case = cases[row['case_id']]
                r = v5.check(case['input'], row['model_evidence'])
                self.assertEqual(case['reference'], r['answer'], row['case_id'])
                self.assertEqual(row['raw_model_answer'], r['raw_model_answer'])
                self.assertEqual(row['model_evidence'], r['model_evidence'])
                self.assertEqual(v3.build_messages(case['input']), v5.build_messages(case['input']))
                self.assert_source_spans(r, case['input']['excerpt'])
        self.assertEqual(49, count)

    def test_adapter_procedure_source_and_runner_binding(self):
        profile = {'id': 'test', 'api_base': 'https://example.test/v1', 'model': 'test', 'system_fingerprint': 'fp', 'max_tokens': 128, 'timeout_seconds': 30}
        case = requirements.load_authored()[1]
        plan = v5.plan_for(case, profile)
        self.assertIn('clause_evidence_alignment.py', pipeline.freeze(plan)['source_sha256_by_file'])
        bad = copy.deepcopy(plan)
        bad['workloads'][1]['procedure_revision'] = v3.PROCEDURE
        with self.assertRaises(ValueError): pipeline.freeze(bad)
        bundles = runner.bundles_for('probe', profile, implementation=v5)
        runner.validate_bundles(bundles, implementation=v5)
        with self.assertRaises(ValueError): runner.validate_bundles(bundles)
        raw = {'decision': 'relevant', 'evidence': 'at least 72 days before the current term ends', 'fact': '72 days'}
        response = {'model': 'test', 'system_fingerprint': 'fp', 'choices': [{'index': 0, 'finish_reason': 'stop', 'message': {'content': json.dumps(raw)}}], 'usage': {'prompt_tokens': 100, 'completion_tokens': 40, 'total_tokens': 140}}
        with patch.object(proxy_inference, 'request', side_effect=[{'data': [{'id': 'test'}]}, response]):
            result = pipeline.invoke(v5.ADAPTER, candidate_case(case), {'profile': profile})
        self.assertEqual({'decision': 'relevant'}, result['answer'])
        self.assertEqual(v5.PROCEDURE, result['evidence_check']['version'])

    def test_audit_reconstructs_alignment_and_rejects_changed_source_span(self):
        profile = {'id': 'replay-test', 'api_base': 'https://example.test/v1', 'model': 'qwen3-4b-instruct-2507-cpu', 'system_fingerprint': 'b11610-091b6a7fc', 'max_tokens': 128, 'timeout_seconds': 30}
        bundles = runner.bundles_for('probe', profile, implementation=v5)
        originals = [json.loads(s) for s in Path('evidence/clause-evidence-v4/probe-results/trials.jsonl').read_text().splitlines()]
        rows = []
        for i, bundle in enumerate(bundles):
            for j, w in enumerate(bundle['plan']['workloads']):
                r = copy.deepcopy(originals[2 * i + j])
                r.update(workload_id=w['id'], candidate_id=w['candidates'][0]['id'], binding_sha256=pipeline.digest(runner.binding(w)))
                if j:
                    checked = v5.check(w['cases'][0]['input'], r['model_evidence'])
                    answer = checked.pop('answer')
                    r.update(checked, output=answer, output_sha256=pipeline.digest(answer))
                    r['quality'] = 'GREEN' if answer == w['cases'][0]['reference'] else 'RED'
                rows.append(r)
        report = {'trials': rows, 'visited_cases': 9, 'unrun_decisions': 0, 'stop_reason': None}
        self.assertTrue(runner.summarize(report, bundles, 'probe', implementation=v5)['stage_passed'])
        changed = copy.deepcopy(report)
        changed['trials'][3]['evidence_check']['fact_span']['start'] += 1
        with self.assertRaises(ValueError): runner.summarize(changed, bundles, 'probe', implementation=v5)


if __name__ == '__main__': unittest.main()
