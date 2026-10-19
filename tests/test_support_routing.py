import copy
import json
from pathlib import Path
import unittest
import tempfile

import support_routing as routing


class SupportRoutingTests(unittest.TestCase):
    def test_fabricated_uncommitted_plan_cannot_be_scored_as_frozen_evidence(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);plan=root/'plan';results=root/'results';plan.mkdir();results.mkdir()
            refs={'a':'x'}
            protocol={'planned_cases':1,'baselines':['rule'],'quality_min_correct':1,
                      'gain_min_correct_over_each_baseline':1,'paired_one_sided_p_max':.05,
                      'model_timeout_seconds':30,'freshness':'test'}
            packet={'payload':{'reference_sha256':routing.digest(refs),'inputs':[{'case_id':'a','input_sha256':'f'*64}],
                               'protocol':protocol,'producer_source':{},'consumer_source':{}},'signature':'forged'}
            for path,value in [(plan/'packet.json',packet),(plan/'references.json',refs),
                (results/'packet.json',packet),(results/'summary.json',{'source_unchanged':True,'packet_sha256':routing.digest(packet),'artifact_sha256':{}}),
                (results/'a.json',{'case_id':'a','input_sha256':'f'*64,'model_calls':1,'model':{'status':'completed','queue':'x'},'latency_ms':1,'baselines':{'rule':{'queue':'x'}}})]:
                path.write_text(json.dumps(value))
            with self.assertRaises(ValueError):routing.score(plan,results,root/'score.json')

    def test_selection_is_stable_disjoint_and_keeps_original_labels_out_of_inputs(self):
        protocol = {'labels': {'a': 'A', 'b': 'B'}, 'cases_per_label': 1, 'experiment_id': 'test'}
        train = [{'text': 'known', 'category': 'a'}, {'text': 'training', 'category': 'b'}]
        test = [{'text': ' KNOWN ', 'category': 'a'}, {'text': 'new A', 'category': 'a'},
                {'text': 'new B', 'category': 'b'}]
        first = routing.select_cases(train, test, protocol)
        self.assertEqual(first, routing.select_cases(train, list(reversed(test)), protocol))
        self.assertEqual(2, len(first['inputs']))
        self.assertTrue(all(set(x) == {'case_id', 'text', 'input_sha256'} for x in first['inputs']))
        self.assertEqual({'a', 'b'}, set(first['references'].values()))
        self.assertEqual(1, len(first['excluded']))

    def test_missing_denominator_and_duplicate_outcomes_refuse_scoring(self):
        refs = {'a': 'x', 'b': 'y'}
        with self.assertRaises(ValueError): routing.grade([], refs, {'planned_cases': 2})
        with self.assertRaises(ValueError): routing.grade([{'case_id': 'a'}, {'case_id': 'a'}], refs, {'planned_cases': 2})

    def test_paired_test_counts_wins_and_losses_not_only_accuracy(self):
        self.assertEqual(1, routing.paired_p(0, 0))
        self.assertEqual(1/32, routing.paired_p(5, 0))
        self.assertGreater(routing.paired_p(5, 4), .05)

    def test_quality_pass_cannot_hide_failure_to_beat_a_strong_baseline(self):
        protocol={'planned_cases':6,'baselines':['strong','weak'], 'quality_min_correct':5,
                  'gain_min_correct_over_each_baseline':1,'paired_one_sided_p_max':.05,
                  'model_timeout_seconds':60}
        refs={str(i):'x' for i in range(6)}
        rows=[{'case_id':str(i),'model_calls':1,'model':{'status':'completed','queue':'x'},
               'latency_ms':10,'baselines':{'strong':{'queue':'x'},'weak':{'queue':'y'}}} for i in range(6)]
        score=routing.grade(rows,refs,protocol)
        self.assertEqual('GREEN',score['quality_gate'])
        self.assertEqual('AMBER',score['incremental_routing_value_gate'])
        self.assertEqual('AMBER',score['business_value_gate'])
        rows[0]['model']['status']='error'
        score=routing.grade(rows,refs,protocol)
        self.assertEqual(5,score['model_correct'])
        self.assertEqual('RED',score['incremental_routing_value_gate'])
