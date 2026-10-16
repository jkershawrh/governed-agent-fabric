"""Prospective behavior tests; only consumed qualification and authored inputs."""
import copy
import json
from pathlib import Path
import unittest
import clause_evidence_notice_forms_v1 as candidate
import clause_evidence_renewal_scope_v2 as prior

ROOT=Path(__file__).resolve().parents[1]
NOTICE='Notice Period To Terminate Renewal'
CONDITIONAL=("This Agreement shall terminate, subject to any automatic renewal or extension for one year as required "
             "by law, upon either party giving at least one hundred twenty (120) days advance written notice to the "
             "other, if not otherwise contrary to applicable law or this Agreement.")
ELECTION=("Unless otherwise terminated as provided herein, the initial term of this Agreement shall be three (3) years "
          "from the Effective Date and shall thereafter be automatically renewed for subsequent one (1) year periods "
          "unless either party notifies the other in writing of its election not to renew the Agreement at least one "
          "hundred twenty (120) days prior to the expiration of the then-current term.")
CALENDAR=("The term of this Agreement will commence on January 1, 1998 and will end on December 31, 1998. Unless either "
          "party gives the other at least ninety days' prior written notice that it has elected not to extend the term "
          "of this Agreement beyond December 31, 1998, the term of this Agreement will be automatically extended until "
          "December 31, 1999. Thereafter this Agreement will automatically be renewed for successive additional periods "
          "of one year, unless either party gives notice of cancellation on or before October 1 of any such year.")
FINITE=("This Agreement shall continue for an initial two (2) years and shall continue thereafter until terminated by "
        "either party upon thirty (30) days' prior written notice to the other party.")
REQUEST=("A party wishing to renew this Agreement shall give the other party notice thereof no less than thirty (30) days "
         "before the expiration of the term then in effect.")
ABSENCE=("In the event that either party does not give such notice, this Agreement shall be automatically renewed for "
         "another one (1) year.")
CONFLICT=("This Agreement may be renewed for successive one (1) year terms by mutual written agreement of the parties. "
          +REQUEST+" "+ABSENCE)


def proposal(text,fact=None,quote=None,decision='relevant',category=NOTICE):
    data={'category':category,'excerpt':text}
    raw={'decision':decision,'evidence':quote if quote is not None else text,'fact':fact} if decision=='relevant' \
        else {'decision':decision,'evidence':None,'fact':None}
    return data,raw


def check(text,fact=None,quote=None,decision='relevant',category=NOTICE):
    return candidate.check(*proposal(text,fact,quote,decision,category))


def consumed(identity):
    adopted=json.loads((ROOT/'evidence/clause-reference-v3/adoption.json').read_text())
    case=next(c for c in adopted['cohorts']['confirmation'] if c['id']==identity)
    rows=[json.loads(line) for line in (ROOT/'evidence/fresh-clause-qualification-v4/results/trials.jsonl').read_text().splitlines()]
    row=next(r for r in rows if r['case_id']==identity)
    return case,row['result']['model_evidence']


class NoticeFormsTests(unittest.TestCase):
    def spans(self,value,text):
        if isinstance(value,dict):
            if {'start','end','text'}<=set(value):
                self.assertIs(type(value['start']),int);self.assertIs(type(value['end']),int)
                self.assertTrue(0<=value['start']<value['end']<=len(text))
                self.assertEqual(text[value['start']:value['end']],value['text'])
            for child in value.values():self.spans(child,text)
        elif isinstance(value,list):
            for child in value:self.spans(child,text)

    def test_consumed_conditional_termination_requires_review(self):
        case,raw=consumed('CUAD-42d034f360db6d3f');r=candidate.check(case['input'],raw)
        self.assertEqual(case['reference'],r['answer']);self.assertEqual({'decision':'needs_review'},r['answer'])
        self.spans(r,case['input']['excerpt'])
        self.assertGreaterEqual(len(r['evidence_check'].get('conditional_termination_spans',[])),1)

    def test_consumed_nonrenewal_election_notice_is_supported(self):
        case,raw=consumed('CUAD-f7f2c483ff30c63c');r=candidate.check(case['input'],raw)
        self.assertEqual(case['reference'],r['answer']);self.assertEqual({'decision':'relevant'},r['answer'])
        self.spans(r,case['input']['excerpt'])
        self.assertIsInstance(r['evidence_check'].get('notice_form_span'),dict)
        self.assertIsInstance(r['evidence_check'].get('fact_span'),dict)

    def test_consumed_calendar_date_cancellation_is_supported(self):
        case,raw=consumed('CUAD-7b8e61f3569446d7');r=candidate.check(case['input'],raw)
        self.assertEqual(case['reference'],r['answer']);self.assertEqual({'decision':'relevant'},r['answer'])
        self.spans(r,case['input']['excerpt'])
        self.assertIn('October 1',r['evidence_check']['fact_span']['text'])

    def test_conditional_termination_variants_require_review(self):
        variants=[(CONDITIONAL,'one hundred twenty days'),
            ("This agreement shall terminate, subject to any automatic renewal as required by applicable law, upon "
             "either party giving at least sixty (60) days' prior written notice to the other party.","sixty (60) days"),
            ("The Agreement shall terminate, subject to any automatic renewal or extension of the term as required "
             "by law, upon either party providing ninety (90) days advance written notice of termination.","ninety (90) days")]
        for text,fact in variants:
            with self.subTest(fact=fact):
                r=check(text,fact);self.assertEqual({'decision':'needs_review'},r['answer']);self.spans(r,text)
                self.assertGreaterEqual(len(r['evidence_check'].get('conditional_termination_spans',[])),1)

    def test_unconditional_termination_and_continuation_support_are_preserved(self):
        r=check(FINITE,'thirty (30) days');self.assertEqual({'decision':'relevant'},r['answer'])
        self.assertEqual([],r['evidence_check'].get('conditional_termination_spans',[]))
        nonrenewal=("This Agreement automatically renews each year unless either party gives thirty (30) days' prior "
                    "written notice of non-renewal.")
        r=check(nonrenewal,'thirty (30) days');self.assertEqual({'decision':'relevant'},r['answer'])
        self.assertEqual([],r['evidence_check'].get('conditional_termination_spans',[]))

    def test_election_notice_variants_are_supported(self):
        variants=[(ELECTION,'one hundred twenty days'),
            ("The initial term is two (2) years and renews automatically unless either party notifies the other in "
             "writing of its election not to renew at least ninety (90) days prior to the end of the then-current term.","ninety (90) days"),
            ("Either party may elect not to extend this Agreement by notifying the other party in writing of its "
             "election not to extend no fewer than forty-five (45) days before the expiration date.","forty-five (45) days")]
        for text,fact in variants:
            with self.subTest(fact=fact):
                r=check(text,fact);self.assertEqual({'decision':'relevant'},r['answer']);self.spans(r,text)
                self.assertIsInstance(r['evidence_check'].get('notice_form_span'),dict)

    def test_negated_or_wrong_purpose_or_mismatched_election_refused(self):
        refused=[("Either party shall not notify the other of its election not to renew this Agreement.","sixty (60) days"),
            ("Either party notifies the other of a material breach within sixty (60) days after its discovery.","sixty (60) days"),
            (ELECTION,'sixty (60) days')]
        for text,fact in refused:
            with self.subTest(text=text[:50]):
                r=check(text,fact);self.assertEqual({'decision':'needs_review'},r['answer']);self.spans(r,text)
        r=check(ELECTION,quote="unless either party notifies the other in writing of its election not to renew the Agreement")
        self.assertEqual({'decision':'needs_review'},r['answer'])

    def test_calendar_date_variants_are_supported(self):
        variants=[(CALENDAR,'October 1'),
            ("This Agreement renews automatically for successive one year periods unless either party gives notice of "
             "cancellation on or before November 15 of any year.","November 15"),
            ("The term shall be renewed for successive periods of one year unless either party gives written notice of "
             "non-renewal by March 31 prior to the start of the next period.","March 31")]
        for text,fact in variants:
            with self.subTest(fact=fact):
                r=check(text,fact);self.assertEqual({'decision':'relevant'},r['answer']);self.spans(r,text)
                self.assertEqual(fact,r['evidence_check']['fact_span']['text'])

    def test_calendar_date_without_renewal_machinery_or_mismatch_refused(self):
        refused=[("Invoices are payable by March 1 of each year.","March 1"),
            (CALENDAR,'November 15'),
            (CALENDAR,'October 32'),
            ("This Agreement renews automatically unless either party gives notice of cancellation on or before October 1.",
             'October 1')]
        for text,fact in refused[:3]:
            with self.subTest(fact=fact):
                r=check(text,fact);self.assertEqual({'decision':'needs_review'},r['answer']);self.spans(r,text)
        text,fact=refused[3]
        r=check(text,fact,quote='This Agreement renews automatically unless either party gives notice of cancellation.')
        self.assertEqual({'decision':'needs_review'},r['answer'])

    def test_renewal_scope_conflict_and_refusal_outcomes_are_preserved(self):
        r=check(CONFLICT,'thirty (30) days',quote=REQUEST)
        self.assertEqual({'decision':'needs_review'},r['answer'])
        self.assertGreaterEqual(len(r['evidence_check'].get('conflict_spans',[])),2)
        r=check(REQUEST,'thirty (30) days')
        self.assertEqual({'decision':'needs_review'},r['answer'])
        self.assertIsInstance(r['evidence_check'].get('notice_purpose_span'),dict)

    def test_clean_positive_support_never_promotes_negative_proposals(self):
        for decision in ('irrelevant','needs_review'):
            r=check(FINITE,decision=decision);self.assertEqual({'decision':decision},r['answer'])

    def test_governing_law_is_isolated_from_notice_form_rules(self):
        text='This Agreement is governed by Texas law. '+CONDITIONAL
        data,raw=proposal(text,'Texas','This Agreement is governed by Texas law.',category='Governing Law')
        before=prior.check(data,raw);r=candidate.check(data,raw)
        self.assertEqual(before['answer'],r['answer']);self.assertEqual([],r['evidence_check'].get('conditional_termination_spans',[]))
        self.spans(r,text)

    def test_prior_trace_raw_proposal_and_authority_are_preserved(self):
        data,raw=proposal(CONDITIONAL,quote="either party giving at least one hundred twenty (120) days advance written notice to the other")
        original=copy.deepcopy((data,raw));before=prior.check(data,raw)
        r=candidate.check(data,raw);self.assertEqual(original,(data,raw))
        self.assertEqual(before['evidence_check'],r['evidence_check'].get('prior_renewal_scope_check'))
        self.assertEqual(raw,r['model_evidence']);self.assertEqual(before['model_evidence_sha256'],r['model_evidence_sha256'])
        self.assertFalse(r['authorizes_execution']);self.assertIs(candidate.SCHEMA,prior.SCHEMA)

    def test_schema_and_actor_input_boundaries_are_unchanged(self):
        data,raw=proposal(FINITE)
        for changed in (dict(raw,extra=True),dict(raw,decision='unknown'),dict(raw,evidence=7)):
            with self.assertRaises(ValueError):candidate.check(data,changed)
        with self.assertRaises(ValueError):candidate.check(dict(data,reference={'decision':'relevant'}),raw)
