import copy
import json
from pathlib import Path
import unittest
from unittest.mock import patch
import clause_decision as clause
import clause_requirements as requirements
import clause_evidence as v3
import clause_evidence_context as v4
import workload_pipeline as pipeline
import proxy_inference
from industry_emulator import candidate_case
from scripts import run_clause_evidence_v3 as runner


class SourceContextTests(unittest.TestCase):
    def test_short_literal_quote_recovers_only_its_own_source_context(self):
        text='Invoices are due within 7 days. The agreement renews unless notice of non-renewal is given at least 72 days before the term ends. Breach may be cured in 21 days.'
        raw={'decision':'relevant','evidence':'at least 72 days before the term ends','fact':'72 days'}
        data={'category':'Notice Period To Terminate Renewal','excerpt':text}
        self.assertEqual({'decision':'needs_review'},v3.check(data,raw)['answer'])
        r=v4.check(data,raw)
        self.assertEqual({'decision':'relevant'},r['answer'])
        self.assertEqual(raw,r['model_evidence'])
        span=r['evidence_check']['context_span']
        self.assertEqual(span['text'],text[span['start']:span['end']])
        self.assertNotIn('Invoices',span['text']);self.assertNotIn('Breach',span['text'])
        self.assertEqual('duration_not_bound_to_notice',r['evidence_check']['quotation_check_status'])
        self.assertFalse(r['evidence_check']['intervened'])

    def test_unrelated_fact_or_made_up_unit_cannot_be_rescued_by_other_sentence(self):
        text='Invoices are due within 7 days. Notice of non-renewal is required at least 120 prior to expiry.'
        data={'category':'Notice Period To Terminate Renewal','excerpt':text}
        for raw in [{'decision':'relevant','evidence':'7 days','fact':'7 days'},
                    {'decision':'relevant','evidence':'120 prior to expiry','fact':'120 days'}]:
            self.assertEqual({'decision':'needs_review'},v4.check(data,raw)['answer'])
        law={'category':'Governing Law','excerpt':'The supplier is incorporated in Texas. This agreement is governed by Oregon law.'}
        self.assertEqual({'decision':'needs_review'},v4.check(law,{'decision':'relevant','evidence':'Texas','fact':'Texas'})['answer'])
        self.assertEqual({'decision':'relevant'},v4.check(law,{'decision':'relevant','evidence':'Oregon','fact':'Oregon'})['answer'])

    def test_missing_ambiguous_invalid_and_negative_outputs_keep_v3_meaning(self):
        data={'category':'Governing Law','excerpt':'This agreement is governed by Texas law. Texas law applies.'}
        for raw in [{'decision':'relevant','evidence':'Texas','fact':'Texas'},
                    {'decision':'relevant','evidence':'English law','fact':'English'},
                    {'decision':'needs_review','evidence':None,'fact':None},
                    {'decision':'irrelevant','evidence':None,'fact':None}]:
            self.assertEqual(v3.check(data,raw)['answer'],v4.check(data,raw)['answer'])
        with self.assertRaises(ValueError):v4.check(data,{'decision':'relevant'})

    def test_replay_all_exposed_v3_responses_recovers_two_regressions_without_new_calls(self):
        cases={c['id']:c for c in requirements.load_authored()+clause.load_references()['cohorts']['qualification40']}
        rows=[json.loads(s) for s in Path('evidence/clause-evidence-v3/probe-results/trials.jsonl').read_text().splitlines()]
        rows=[r for r in rows if r['workload_id']=='model-v3'];self.assertEqual(9,len(rows))
        for row in rows:
            case=cases[row['case_id']];r=v4.check(case['input'],row['model_evidence'])
            self.assertEqual(case['reference'],r['answer'],case['id'])
            self.assertEqual(row['raw_model_answer'],r['raw_model_answer'])
            self.assertEqual(v3.build_messages(case['input']),v4.build_messages(case['input']))

    def test_v4_plan_adapter_and_runner_bind_the_context_checker(self):
        p={'id':'test','api_base':'https://example.test/v1','model':'test','system_fingerprint':'fp','max_tokens':128,'timeout_seconds':30}
        case=requirements.load_authored()[1]
        plan=v4.plan_for(case,p);b=pipeline.freeze(plan)
        self.assertIn('clause_evidence_context.py',b['source_sha256_by_file'])
        self.assertEqual(v4.PROCEDURE,plan['workloads'][1]['procedure_revision'])
        bad=copy.deepcopy(plan);bad['workloads'][1]['procedure_revision']=v3.PROCEDURE
        with self.assertRaises(ValueError):pipeline.freeze(bad)
        bundles=runner.bundles_for('probe',p,implementation=v4)
        self.assertEqual(9,len(bundles));runner.validate_bundles(bundles,implementation=v4)
        with self.assertRaises(ValueError):runner.validate_bundles(bundles)
        raw={'decision':'relevant','evidence':'at least 72 days before the current term ends','fact':'72 days'}
        response={'model':'test','system_fingerprint':'fp','choices':[{'index':0,'finish_reason':'stop','message':{'content':json.dumps(raw)}}],'usage':{'prompt_tokens':100,'completion_tokens':40,'total_tokens':140}}
        with patch.object(proxy_inference,'request',side_effect=[{'data':[{'id':'test'}]},response]):
            result=pipeline.invoke(v4.ADAPTER,candidate_case(case),{'profile':p})
        self.assertEqual({'decision':'relevant'},result['answer']);self.assertEqual(v4.PROCEDURE,result['evidence_check']['version'])

    def test_audit_reconstructs_context_and_rejects_a_changed_span(self):
        profile={'id':'replay-test','api_base':'https://example.test/v1','model':'qwen3-4b-instruct-2507-cpu','system_fingerprint':'b11610-091b6a7fc','max_tokens':128,'timeout_seconds':30}
        bundles=runner.bundles_for('probe',profile,implementation=v4)
        originals=[json.loads(s) for s in Path('evidence/clause-evidence-v3/probe-results/trials.jsonl').read_text().splitlines()]
        rows=[]
        for i,bundle in enumerate(bundles):
            for j,w in enumerate(bundle['plan']['workloads']):
                r=copy.deepcopy(originals[2*i+j]);r.update(workload_id=w['id'],candidate_id=w['candidates'][0]['id'],binding_sha256=pipeline.digest(runner.binding(w)))
                if j==1:
                    checked=v4.check(w['cases'][0]['input'],r['model_evidence']);answer=checked.pop('answer');r.update(checked,output=answer,output_sha256=pipeline.digest(answer))
                    r['quality']='GREEN' if answer==w['cases'][0]['reference'] else 'RED'
                rows.append(r)
        report={'trials':rows,'visited_cases':9,'unrun_decisions':0,'stop_reason':None}
        summary=runner.summarize(report,bundles,'probe',implementation=v4)
        self.assertTrue(summary['stage_passed']);self.assertEqual(4,summary['candidate_statistics']['model-v4']['raw_correct'])
        changed=copy.deepcopy(report);changed['trials'][3]['evidence_check']['context_span']['start']+=1
        with self.assertRaises(ValueError):runner.summarize(changed,bundles,'probe',implementation=v4)


if __name__=='__main__':unittest.main()
