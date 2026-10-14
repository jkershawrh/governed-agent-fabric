import unittest
from operational_eval import freeze_digest, validate_labels, reliability_verdict

class OperationalEvaluationTests(unittest.TestCase):
    def test_labels_must_be_independent_and_bound_before_run(self):
        packet={'case_ids':['C01'],'corpus_sha256':'a'*64}
        labels={'corpus_sha256':'a'*64,'reviewer_kind':'model','labels':[{'case_id':'C01','assessment':'blocked','critical_evidence_ids':['e1'],'acceptable_next_actions':['review'],'rationale':'e1'}]}
        with self.assertRaises(ValueError):validate_labels(packet,labels)
    def test_missing_case_labels_cannot_pass(self):
        with self.assertRaises(ValueError):validate_labels({'case_ids':['C01'],'corpus_sha256':'a'*64},{'corpus_sha256':'a'*64,'reviewer_kind':'human','labels':[]})
    def test_changed_corpus_rejected(self):
        with self.assertRaises(ValueError):validate_labels({'case_ids':['C01'],'corpus_sha256':'a'*64},{'corpus_sha256':'b'*64,'reviewer_kind':'human','labels':[]})
    def test_corpus_binding_is_canonical(self):
        self.assertEqual(freeze_digest({'a':1,'b':2}),freeze_digest({'b':2,'a':1}))
    def test_timeout_is_measured_reliability_failure_not_quality_label(self):
        v=reliability_verdict([{'outcome':'timeout'}],required_trials=1)
        self.assertEqual(v['color'],'RED');self.assertEqual(v['quality_status'],'not_scored')
    def test_incomplete_reliability_run_is_amber(self):
        self.assertEqual(reliability_verdict([],required_trials=12)['color'],'AMBER')
    def test_truncation_cannot_pass(self):
        self.assertEqual(reliability_verdict([{'outcome':'completed','elapsed_seconds':20,'finish_reason':'length','schema_valid':True}],required_trials=1)['color'],'RED')
    def test_green_is_only_for_complete_bounded_run(self):
        self.assertEqual(reliability_verdict([{'outcome':'completed','elapsed_seconds':20,'finish_reason':'stop','schema_valid':True}],required_trials=1)['color'],'GREEN')
