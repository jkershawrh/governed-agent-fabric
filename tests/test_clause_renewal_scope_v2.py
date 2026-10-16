"""Prospective behavior tests; only consumed qualification and authored inputs."""
import copy
import json
from pathlib import Path
import unittest
import clause_evidence_renewal_scope_v2 as candidate
import clause_evidence_term_scope_v1 as prior

ROOT=Path(__file__).resolve().parents[1]
NOTICE='Notice Period To Terminate Renewal'
FINITE=('This Agreement shall continue for an initial two (2) years and shall continue thereafter until terminated by either party upon thirty (30) days\' prior written notice to the other party.')
REQUEST=('A party wishing to renew this Agreement shall give the other party notice thereof no less than thirty (30) days before the expiration of the term then in effect.')
ABSENCE=('In the event that either party does not give such notice, this Agreement shall be automatically renewed for another one (1) year.')
MUTUAL=('This Agreement may be renewed for successive one (1) year terms by mutual written agreement of the parties.')
CONFLICT=MUTUAL+' '+REQUEST+' '+ABSENCE


def proposal(text,fact='thirty (30) days',quote=None,decision='relevant',category=NOTICE):
    data={'category':category,'excerpt':text}
    raw={'decision':decision,'evidence':text if quote is None else quote,'fact':fact} if decision=='relevant' else {'decision':decision,'evidence':None,'fact':None}
    return data,raw


def check(text=FINITE,fact='thirty (30) days',quote=None,decision='relevant',category=NOTICE):
    return candidate.check(*proposal(text,fact,quote,decision,category))


def consumed(identity):
    adopted=json.loads((ROOT/'evidence/clause-reference-v3/adoption.json').read_text())
    case=next(c for c in adopted['cohorts']['qualification'] if c['id']==identity)
    rows=[json.loads(line) for line in (ROOT/'evidence/fresh-clause-qualification-v3/results/trials.jsonl').read_text().splitlines()]
    row=next(r for r in rows if r['case_id']==identity)
    return case,row['result']['model_evidence']


class RenewalScopeTests(unittest.TestCase):
    def spans(self,value,text):
        if isinstance(value,dict):
            if {'start','end','text'}<=set(value):
                self.assertIs(type(value['start']),int);self.assertIs(type(value['end']),int)
                self.assertTrue(0<=value['start']<value['end']<=len(text))
                self.assertEqual(text[value['start']:value['end']],value['text'])
            for child in value.values():self.spans(child,text)
        elif isinstance(value,list):
            for child in value:self.spans(child,text)

    def review(self,text=FINITE,fact='thirty (30) days',quote=None,decision='relevant'):
        r=check(text,fact,quote,decision);self.assertEqual({'decision':'needs_review'},r['answer']);self.spans(r,text)
        return r

    def test_consumed_post_initial_continuation_is_supported(self):
        case,raw=consumed('CUAD-e0a6a19477308184');r=candidate.check(case['input'],raw)
        self.assertEqual(case['reference'],r['answer']);self.assertEqual('relevant',r['answer']['decision'])
        self.spans(r,case['input']['excerpt'])
        for key in ('initial_term_span','renewal_context_span','notice_action_span','fact_span'):
            self.assertIsInstance(r['evidence_check'].get(key),dict)

    def test_consumed_conflicting_mechanism_requires_review(self):
        case,raw=consumed('CUAD-214d00ab46f0693e');r=candidate.check(case['input'],raw)
        self.assertEqual(case['reference'],r['answer']);self.spans(r,case['input']['excerpt'])
        self.assertGreaterEqual(len(r['evidence_check'].get('conflict_spans',[])),2)

    def test_successful_ambiguous_period_referral_is_preserved(self):
        case,raw=consumed('CUAD-f4bdeddb58a31d49');r=candidate.check(case['input'],raw)
        self.assertEqual(case['reference'],r['answer']);self.assertEqual({'decision':'needs_review'},r['answer'])
        self.assertEqual(raw,r['model_evidence'])

    def test_finite_term_and_notice_variations_have_source_proof(self):
        variants=[(FINITE,'thirty (30) days'),
          ('The Agreement shall remain in force for an initial six (6) months and will continue thereafter until terminated by either party upon fourteen (14) calendar days\' prior written notice to the other party.','fourteen (14) calendar days'),
          ('This Agreement shall commence on the Effective Date and continue in full force and effect until the end of the twelfth (12th) Contract Year, and shall continue in full force and effect thereafter until terminated by either Party by providing forty-five (45) calendar days\' prior written notice of termination to the other Party.','forty-five (45) calendar days'),
          ('This Agreement shall continue for an initial one (1) year and shall continue thereafter until terminated by either party upon two (2) weeks\' prior written notice to the other party.','two (2) weeks')]
        for text,fact in variants:
            with self.subTest(fact=fact):
                r=check(text,fact);self.assertEqual({'decision':'relevant'},r['answer']);self.spans(r,text)
                for key in ('initial_term_span','renewal_context_span','notice_action_span','fact_span'):
                    self.assertIsInstance(r['evidence_check'].get(key),dict)

    def test_short_quote_and_normalization_map_to_exact_source(self):
        text=FINITE.upper().replace(' ',' \n ')
        quote="THIRTY (30) DAYS' PRIOR WRITTEN NOTICE TO THE OTHER PARTY"
        r=check(text,'30 days',quote);self.assertEqual({'decision':'relevant'},r['answer']);self.spans(r,text)
        self.assertIn('THIRTY',r['evidence_check']['fact_span']['text'])

    def test_directly_connected_initial_term_and_continuation_sentences(self):
        text=('The initial term of this Agreement is two (2) years. Thereafter, this Agreement shall continue until terminated by either party upon fifteen (15) days\' prior written notice to the other party.')
        r=check(text,'fifteen (15) days');self.assertEqual({'decision':'relevant'},r['answer']);self.spans(r,text)
        self.assertLess(r['evidence_check']['initial_term_span']['end'],r['evidence_check']['renewal_context_span']['start'])

    def test_unidentified_invalid_or_indefinite_initial_scope_cannot_support(self):
        for initial in ('an initial term','an initial zero (0) years','an initial two (3) years','an initial -2 years','an indefinite term'):
            with self.subTest(initial=initial):self.review(FINITE.replace('an initial two (2) years',initial))
        self.review("This Agreement shall continue until terminated by either party upon thirty (30) days' prior written notice to the other party.")

    def test_optional_negated_and_unrelated_continuation_cannot_support(self):
        for text in (FINITE.replace('shall continue thereafter','may continue thereafter'),
                     FINITE.replace('shall continue thereafter','shall not continue thereafter'),
                     FINITE.replace('shall continue thereafter','shall continue thereafter only by mutual agreement'),
                     FINITE.replace('and shall continue thereafter','and the insurance policy shall continue thereafter'),
                     FINITE.replace('terminated by either party','terminated only for breach by either party')):
            with self.subTest(text=text):self.review(text)

    def test_source_links_cannot_be_borrowed_across_unrelated_sentences_or_sections(self):
        for text in ("An unrelated lease has an initial two (2) years term. This Agreement shall continue thereafter until terminated by either party upon thirty (30) days' prior written notice to the other party.",
                     "The initial term of this Agreement is two (2) years.\n\nNew section. Thereafter, this Agreement shall continue until terminated by either party upon thirty (30) days' prior written notice to the other party."):
            self.review(text)

    def test_notice_action_and_amount_are_not_optional(self):
        for text in (FINITE.replace('written notice','oral discussion'),FINITE.replace('prior written notice','prior written invoice'),
                     FINITE.replace('thirty (30) days', 'an agreed period'),FINITE.replace('thirty (30) days','thirty (31) days'),
                     FINITE.replace('thirty (30) days','zero (0) days')):
            self.review(text)

    def test_wrong_amount_unit_qualifier_and_nonliteral_quote_are_refused(self):
        for fact in ('31 days','30 months','30 business days','two (2) years','30 days and 60 days'):
            with self.subTest(fact=fact):self.review(fact=fact)
        self.review(quote='invented thirty (30) days prior written notice')
        text=FINITE.replace('thirty (30) days','thirty (30) business days')
        self.review(text,'30 days');self.assertEqual({'decision':'relevant'},check(text,'30 business days')['answer'])

    def test_notice_requesting_renewal_does_not_support_nonrenewal_claim(self):
        variants=[(REQUEST,'thirty (30) days'),
          ('A party desiring to renew this Agreement must give written notice of its intention to renew at least twenty (20) days before the term expires.','twenty (20) days'),
          ('Either party shall give forty (40) days\' written notice of its intention to renew this Agreement.','forty (40) days')]
        for text,fact in variants:
            r=self.review(text,fact);self.assertIsInstance(r['evidence_check'].get('notice_purpose_span'),dict)

    def test_notice_of_nonrenewal_is_not_confused_with_request_to_renew(self):
        variants=[("This Agreement automatically renews each year unless either party gives thirty (30) days' prior written notice of non-renewal.",'thirty (30) days'),
          ("This Agreement automatically renews each year unless either party gives thirty (30) days' prior written notice of its intention not to renew.",'thirty (30) days')]
        for text,fact in variants:
            r=check(text,fact);self.assertEqual({'decision':'relevant'},r['answer']);self.assertEqual([],r['evidence_check'].get('conflict_spans',[]))

    def test_conflict_requires_review_for_relevant_irrelevant_and_review_proposals(self):
        for decision in ('relevant','irrelevant','needs_review'):
            r=self.review(CONFLICT,quote=REQUEST,decision=decision)
            self.assertEqual(decision,r['raw_model_answer']['decision'])
            self.assertGreaterEqual(len(r['evidence_check'].get('conflict_spans',[])),2)

    def test_conflict_does_not_depend_on_mutual_agreement_prefix_or_notice_amount(self):
        for text,fact in [(REQUEST+' '+ABSENCE,'thirty (30) days'),
                          ((REQUEST+' '+ABSENCE).replace('thirty (30)','sixty (60)'),'sixty (60) days')]:
            r=self.review(text,fact,quote=text[:text.index('In the event')].strip())
            self.assertGreaterEqual(len(r['evidence_check'].get('conflict_spans',[])),2)

    def test_case_and_spacing_do_not_hide_source_conflict(self):
        text=CONFLICT.upper().replace(' ',' \n ')
        r=self.review(text,'30 days',quote=REQUEST.upper());self.spans(r,text)
        self.assertGreaterEqual(len(r['evidence_check'].get('conflict_spans',[])),2)

    def test_expiry_when_no_request_is_given_does_not_create_false_conflict(self):
        text=REQUEST+' In the event that either party does not give such notice, this Agreement shall expire at the end of its term.'
        r=check(text,decision='irrelevant');self.assertEqual({'decision':'irrelevant'},r['answer'])
        self.assertEqual([],r['evidence_check'].get('conflict_spans',[]))

    def test_unrelated_subject_or_separated_paragraph_cannot_supply_conflict(self):
        for tail in (ABSENCE.replace('this Agreement','an unrelated purchase order'),
                     'An unrelated invoice is payable within ten days. '+ABSENCE):
            r=check(REQUEST+' '+tail,decision='irrelevant');self.assertEqual({'decision':'irrelevant'},r['answer'])
            self.assertEqual([],r['evidence_check'].get('conflict_spans',[]))
        r=check(REQUEST+'\n\n'+ABSENCE,decision='irrelevant');self.assertEqual({'decision':'irrelevant'},r['answer'])

    def test_supported_nonrenewal_fact_keeps_its_scope_beside_an_optional_renewal_request(self):
        positive="This Agreement automatically renews each year unless either party gives forty-five (45) days' prior written notice of non-renewal."
        text=REQUEST+' '+positive;r=check(text,'forty-five (45) days',positive)
        self.assertEqual({'decision':'relevant'},r['answer']);self.spans(r,text)
        self.assertEqual('forty-five (45) days',r['evidence_check']['fact_span']['text'])

    def test_clean_positive_support_never_promotes_negative_or_review_proposals(self):
        for decision in ('irrelevant','needs_review'):
            r=check(FINITE,decision=decision);self.assertEqual({'decision':decision},r['answer'])

    def test_governing_law_is_isolated_from_renewal_scope_rules(self):
        text='This Agreement is governed by Texas law. '+CONFLICT
        data,raw=proposal(text,'Texas','This Agreement is governed by Texas law.',category='Governing Law')
        before=prior.check(data,raw);r=candidate.check(data,raw)
        self.assertEqual(before['answer'],r['answer']);self.assertEqual([],r['evidence_check'].get('conflict_spans',[]));self.spans(r,text)

    def test_prior_trace_raw_proposal_and_authority_are_preserved(self):
        data,raw=proposal(CONFLICT,quote=REQUEST);original=copy.deepcopy((data,raw));before=prior.check(data,raw)
        r=candidate.check(data,raw);self.assertEqual(original,(data,raw))
        self.assertEqual(before['evidence_check'],r['evidence_check'].get('prior_term_scope_check'))
        self.assertEqual(raw,r['model_evidence']);self.assertEqual(before['model_evidence_sha256'],r['model_evidence_sha256'])
        self.assertFalse(r['authorizes_execution']);self.assertIs(candidate.SCHEMA,prior.SCHEMA)

    def test_schema_and_actor_input_boundaries_are_unchanged(self):
        data,raw=proposal(FINITE)
        for changed in (dict(raw,extra=True),dict(raw,decision='unknown'),dict(raw,evidence=7)):
            with self.assertRaises(ValueError):candidate.check(data,changed)
        with self.assertRaises(ValueError):candidate.check(dict(data,reference={'decision':'relevant'}),raw)
