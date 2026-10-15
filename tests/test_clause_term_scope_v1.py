import copy
import json
from pathlib import Path
import unittest
import clause_evidence_term_scope_v1 as candidate
import clause_evidence_composition as prior

ROOT=Path(__file__).resolve().parents[1]
NOTICE='Notice Period To Terminate Renewal'
BASE=('After an initial two-year term, this agreement continues month to month unless a party gives written notice of termination at least thirty-five (35) days before the month ends for standard service or eighty (80) days before the month ends for premium service.')

def check(text=BASE,fact='thirty-five (35) days',quote=None,decision='relevant',category=NOTICE):
    return candidate.check({'category':category,'excerpt':text},{'decision':decision,'evidence':text if quote is None else quote,'fact':fact})

class TermScopeTests(unittest.TestCase):
    def spans(self,value,text):
        if isinstance(value,dict):
            if {'start','end','text'}<=set(value):
                self.assertTrue(0<=value['start']<value['end']<=len(text));self.assertEqual(text[value['start']:value['end']],value['text'])
            for child in value.values():self.spans(child,text)
        elif isinstance(value,list):
            for child in value:self.spans(child,text)

    def assert_review(self,text=BASE,fact='thirty-five (35) days',quote=None):
        self.assertEqual({'decision':'needs_review'},check(text,fact,quote)['answer'])

    def test_explicit_initial_term_and_monthly_notice_variants(self):
        variants=[(BASE,'thirty-five (35) days'),
          ('Following the initial six-month term, the agreement shall continue month-to-month unless either party provides written notice of non-renewal at least twenty days before the current month ends.','twenty days'),
          ('After the initial one-year term, this agreement will continue month to month unless either party delivers written notice of termination at least twelve calendar days before each month ends for retail service and twenty-four calendar days before each month ends for wholesale service.','twelve calendar days')]
        for text,fact in variants:
            r=check(text,fact);self.assertEqual({'decision':'relevant'},r['answer']);self.spans(r,text)
            before=prior.check({'category':NOTICE,'excerpt':text},{'decision':'relevant','evidence':text,'fact':fact})
            if before['answer']=={'decision':'relevant'}:
                self.assertEqual(before['evidence_check']['status'],r['evidence_check']['status'])
            else:
                self.assertEqual('supported_explicit_monthly_scope',r['evidence_check']['status'])
                for key in ('initial_term_span','renewal_context_span','notice_action_span','deadline_span','fact_span'):
                    self.assertIsInstance(r['evidence_check'][key],dict)

    def test_each_alternative_keeps_its_own_condition(self):
        for fact,condition in [('thirty-five (35) days','standard service'),('eighty (80) days','premium service')]:
            r=check(fact=fact);self.assertEqual({'decision':'relevant'},r['answer']);self.assertIn(condition,r['evidence_check']['condition_span']['text']);self.assertEqual(fact,r['evidence_check']['fact_span']['text']);self.spans(r,BASE)

    def test_whitespace_case_and_short_quote_map_to_exact_source(self):
        text=BASE.upper().replace(' ', ' \n ');fact='THIRTY-FIVE \n (35) \n DAYS'
        quote='THIRTY-FIVE (35) DAYS before the month ends for standard service'
        r=check(text,fact,quote);self.assertEqual({'decision':'relevant'},r['answer']);self.spans(r,text)

    def test_no_condition_is_needed_for_one_explicit_notice_period(self):
        text=BASE[:BASE.index(' for standard service')]+'.';r=check(text);self.assertEqual({'decision':'relevant'},r['answer']);self.assertIsNone(r['evidence_check']['condition_span'])

    def test_missing_invalid_initial_term_and_indefinite_start_refused(self):
        for initial in ('After that period','After an initial term','After an initial zero-year term','After an initial -2-year term','After an initial two (3)-year term','From signature','While an initial two-year term is active'):
            self.assert_review(BASE.replace('After an initial two-year term',initial))

    def test_unrelated_subject_and_nonmonthly_scope_refused(self):
        for subject in ('an unrelated policy','the supplier','the subscription invoice'):
            self.assert_review(BASE.replace('this agreement',subject))
        self.assert_review(BASE.replace('month to month','quarter to quarter'))

    def test_negation_and_unsupported_condition_tails_refused(self):
        for changed in (BASE.replace('continues','does not continue'),BASE.replace('a party gives','no party gives'),BASE.replace(' for standard service',' unless another policy applies for standard service'),BASE[:-1]+' unless the provider waives it.',BASE.replace('for standard service','for standard service but not premium service')):
            self.assert_review(changed)

    def test_notice_action_and_deadline_are_required(self):
        for changed in (BASE.replace('written notice','notice'),BASE.replace('notice of termination','notice of a meeting'),BASE.replace('before','after'),BASE.replace('before the month ends','within the month'),BASE.replace('at least','approximately')):
            self.assert_review(changed)

    def test_payment_cure_and_default_do_not_supply_notice_support(self):
        for word in ('payment','invoice','cure','breach','default','insurance'):
            self.assert_review(BASE.replace('standard service',word+' service'))

    def test_fact_cannot_be_initial_term_wrong_amount_unit_or_qualifier(self):
        for fact in ('two-year','36 days','35 business days','35 weeks','80 calendar days','35 days;80 days'):
            self.assert_review(fact=fact)
        for amount in ('thirty-five (36) days','zero days','-35 days','thirty-five','thirty-five point five days'):
            self.assert_review(BASE.replace('thirty-five (35) days',amount),fact='35 days')

    def test_context_cannot_be_borrowed_across_sentence_boundary(self):
        self.assert_review(BASE.replace(' unless ','. A party gives written notice of termination at least 7 days. Unless '))
        self.assert_review(BASE.replace('term, this agreement','term. This agreement'))

    def test_quote_must_contain_selected_supported_fact(self):
        self.assert_review(quote='invented ninety days written notice')
        self.assert_review(quote='eighty (80) days before the month ends for premium service')

    def test_negative_and_review_proposals_are_not_promoted(self):
        for decision in ('irrelevant','needs_review'):
            raw={'decision':decision,'evidence':None,'fact':None};data={'category':NOTICE,'excerpt':BASE}
            r=candidate.check(data,raw);self.assertEqual({'decision':decision},r['answer']);self.assertEqual(raw,r['model_evidence'])

    def test_existing_rejection_and_trace_are_retained(self):
        data={'category':NOTICE,'excerpt':BASE};raw={'decision':'relevant','evidence':BASE,'fact':'thirty-five (35) days'}
        before=prior.check(data,raw);r=candidate.check(data,raw)
        self.assertEqual(before['evidence_check'],r['evidence_check']['prior_v7_check']);self.assertEqual(raw,r['model_evidence']);self.assertFalse(r['authorizes_execution']);self.assertEqual(before['model_evidence_sha256'],r['model_evidence_sha256'])

    def test_governing_law_answer_and_old_trace_are_preserved(self):
        data={'category':'Governing Law','excerpt':'This agreement is governed by the laws of Texas.'};raw={'decision':'relevant','evidence':data['excerpt'],'fact':'Texas'}
        before=prior.check(data,raw);r=candidate.check(data,raw);self.assertEqual(before['answer'],r['answer']);self.assertEqual(before['evidence_check'],r['evidence_check']['prior_v7_check']);self.assertIs(candidate.SCHEMA,prior.SCHEMA)

    def test_combined_paraphrase_still_requires_review(self):
        report=json.loads((ROOT/'evidence/clause-broader-development-v11/results/multiduration-failure-diagnosis.json').read_text())
        from clause_broader_development_v11 import cases
        data=next(c['input'] for c in cases() if c['id']==report['case_id']);raw=report['variants'][0]['model_evidence']
        r=candidate.check(data,raw);self.assertEqual({'decision':'needs_review'},r['answer']);self.assertEqual('fact_not_source_bound',r['evidence_check']['status'])

    def test_alternatives_require_distinct_service_conditions(self):
        self.assert_review(BASE.replace(' for standard service',''))
        self.assert_review(BASE.replace('premium service','standard service'))

    def test_every_alternative_must_parse_before_accepting_first_fact(self):
        self.assert_review(BASE.replace('eighty (80) days','eighty (81) days'))
        self.assert_review(BASE.replace('eighty (80) days','eighty (80)'))
        self.assert_review(BASE[:-1]+' or an unspecified period.')
        text=BASE[:-1]+' or one hundred days before the month ends for enterprise plans.'
        r=check(text,'one hundred days');self.assertEqual({'decision':'relevant'},r['answer']);self.assertIn('enterprise plans',r['evidence_check']['condition_span']['text']);self.spans(r,text)

    def test_qualifier_cannot_be_dropped_in_new_scope(self):
        text=BASE.replace('thirty-five (35) days','thirty-five (35) business days')
        self.assert_review(text,'35 days')
        self.assertEqual({'decision':'relevant'},check(text,'35 business days')['answer'])

    def test_unrelated_prefix_does_not_change_exact_supported_offsets(self):
        text='An unrelated invoice is payable within 35 days. '+BASE
        r=check(text,quote=BASE);self.assertEqual({'decision':'relevant'},r['answer']);self.spans(r,text)
        self.assertGreater(r['evidence_check']['initial_term_span']['start'],0)

    def test_same_preserved_v12_case_accepts_each_literal_alternative(self):
        bundle=json.loads((ROOT/'contracts/clause-single-fact-contrasts-v12.json').read_text());case=bundle['cases'][0]
        self.assertEqual(BASE,case['input']['excerpt'])
        for fact in ('thirty-five (35) days','eighty (80) days'):
            self.assertEqual(case['reference'],check(case['input']['excerpt'],fact)['answer'])
