import copy
import hashlib
import json
import tempfile
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

import clause_reference_v2 as refs
import clause_decision as old
import public_benchmark as benchmark
import reference_review
import workload_pipeline as pipeline
from industry_emulator import candidate_case


class NewReferenceBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.pins={}
        self.groups={};packet_rows=[];review_rows=[]
        for group in ('qualification','confirmation'):
            cases=[];audit=[]
            for i in range(40):
                name=group+'-'+str(i)
                text='This agreement is governed by Texas law.'
                data={'category':'Governing Law','excerpt':text}
                provisional={'relevant':True}
                case={'id':name,'origin':'actual-exposed','input':data,
                      'reference':provisional,'reference_sha256':benchmark.digest(provisional)}
                cases.append(case);audit.append({'case_id':name,'source_document':name+'-source'})
                packet_rows.append({'case_id':name,**data,'definition':benchmark.DEFINITIONS['Governing Law'],'input_sha256':benchmark.digest(data)})
                decision=(True,False,None)[i%3]
                review_rows.append({'case_id':name,'input_sha256':benchmark.digest(data),'relevant':decision,
                    'status':'unresolved' if decision is None else 'resolved',
                    'supporting_quote':text if decision is True else None,'start':0 if decision is True else None,
                    'end':len(text) if decision is True else None,'rationale':'Authored fixture judgment.',
                    'ambiguity_note':'Authored missing-information fixture.' if decision is None else None})
            self.groups[group]=cases
            self.write(refs.COHORT_FILES[group],{'cases':cases,'cases_sha256':benchmark.digest(cases),'audit_rows':audit})
        packet={'schema_version':'fabric.public-reference-review-packet/v1','cases':packet_rows,'packet_sha256':benchmark.digest(packet_rows)}
        self.write(refs.PACKET_FILE,packet)
        self.write(refs.PREPARATION_FILE,{'fixture_only':True})
        self.write(refs.RAW_FILE,{'cases':review_rows})
        review={'schema_version':reference_review.REVIEW_VERSION,'raw_submission_sha256':self.pins[refs.RAW_FILE],
                'completed_at':'2026-10-15T00:00:00Z','reviewer':{'id':'fixture-reviewer','method':'model-based',
                'context':'independent-context','prior_labels_accessed':False,'candidate_results_accessed':False},
                'packet_sha256':[packet['packet_sha256']],'cases':review_rows}
        self.write(refs.REVIEW_FILE,review)
        report=reference_review.assess([c for group in self.groups.values() for c in group],[packet],review)
        self.write(refs.SUMMARY_FILE,{'raw_submission_sha256':self.pins[refs.RAW_FILE],
                                    'report_sha256':benchmark.digest(report),'planned_cases':80})
        self.patchers=[patch.object(refs,'ROOT',self.root),patch.object(refs,'FILE_PINS',self.pins),
                       patch.object(refs,'ADOPTION_PATH',self.root/'adoption.json'),
                       patch.object(refs,'ADOPTION_SHA256',None),patch.object(refs,'APPROVAL_SHA256',None)]
        for p in self.patchers:p.start();self.addCleanup(p.stop)
        self.profile={'id':'fixture','api_base':'https://example.test/v1','model':'fixture',
                      'system_fingerprint':'fp','max_tokens':128,'timeout_seconds':30}

    def write(self,name,value):
        path=self.root/name;path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(json.dumps(value,indent=2)+'\n')
        self.pins[name]=hashlib.sha256(path.read_bytes()).hexdigest()

    def adoption(self):
        proposal=refs.propose()
        approval={'schema_version':'fabric.reference-owner-decision/v2','decision':'adopt',
                  'proposal_sha256':benchmark.digest(proposal),'raw_review_sha256':self.pins[refs.RAW_FILE],
                  'owner_quote':'Test fixture only: adopt this proposed set.',
                  'at':'2026-10-15T00:10:00Z','preserve_historical_scores':True,
                  'adopt_disputed_corrections':True,'map_unresolved_to_needs_review':True,
                  'authorizes_execution':False}
        record=refs.adopt(proposal,approval)
        path=self.root/'adoption.json';path.write_text(json.dumps(record,indent=2)+'\n')
        self.adoption_pin=hashlib.sha256(path.read_bytes()).hexdigest()
        self.approval_pin=benchmark.digest(approval)
        return record

    def approved_pins(self):
        return patch.multiple(refs,ADOPTION_SHA256=self.adoption_pin,APPROVAL_SHA256=self.approval_pin)

    def test_proposal_preserves_every_case_label_and_unresolved_judgment(self):
        before=copy.deepcopy(self.groups);proposal=refs.propose()
        self.assertEqual('proposed',proposal['status']);self.assertIsNone(proposal['approval'])
        self.assertFalse(proposal['authorizes_execution'])
        self.assertEqual([40,40],[len(c) for c in proposal['cohorts'].values()])
        for group,cases in proposal['cohorts'].items():
            for i,case in enumerate(cases):
                self.assertEqual(self.groups[group][i]['input'],case['input'])
                self.assertEqual('actual-exposed',case['origin'])
                self.assertEqual(('relevant','irrelevant','needs_review')[i%3],case['reference']['decision'])
                self.assertEqual({'relevant':True},case['reference_adoption']['original_reference'])
        self.assertEqual(before,self.groups)
        self.assertEqual(26,len(proposal['adjudications']))

    def test_missing_adoption_or_unpinned_self_approval_never_loads(self):
        with self.assertRaises(ValueError):refs.load_references()
        self.adoption()
        with self.assertRaises(ValueError):refs.load_references()
        with patch.object(refs,'ADOPTION_SHA256',self.adoption_pin):
            with self.assertRaises(ValueError):refs.load_references()

    def test_approval_must_bind_full_proposal_policy_and_review(self):
        record=self.adoption();proposal=refs.propose();approval=record['approval']
        for key,value in [('decision','defer'),('proposal_sha256','0'*64),('raw_review_sha256','0'*64),
                          ('preserve_historical_scores',False),('adopt_disputed_corrections',False),
                          ('map_unresolved_to_needs_review',False),('authorizes_execution',True),
                          ('owner_quote',''),('at','not-a-date')]:
            with self.subTest(field=key):
                with self.assertRaises(ValueError):refs.adopt(proposal,{**approval,key:value})
        changed=copy.deepcopy(proposal);changed['cohorts']['qualification'].pop()
        adjusted={**approval,'proposal_sha256':benchmark.digest(changed)}
        with self.assertRaises(ValueError):refs.adopt(changed,adjusted)

    def test_changed_source_and_replacement_digests_do_not_pass_loading(self):
        record=self.adoption()
        with self.approved_pins():
            self.assertEqual(record,refs.load_references())
            changed=copy.deepcopy(record);changed['cohorts']['qualification'][0]['reference']={'decision':'irrelevant'}
            path=self.root/'adoption.json';path.write_text(json.dumps(changed)+'\n')
            with self.assertRaises(ValueError):refs.load_references()
            with patch.object(refs,'ADOPTION_SHA256',hashlib.sha256(path.read_bytes()).hexdigest()):
                with self.assertRaises(ValueError):refs.load_references()
        path=self.root/refs.PACKET_FILE;path.write_text('{}')
        with self.assertRaises(ValueError):refs.propose()

    def test_only_exact_typed_case_and_output_can_grade(self):
        record=self.adoption();case=record['cohorts']['qualification'][0]
        with self.approved_pins():
            self.assertEqual('GREEN',refs.verify(case,{'decision':'relevant'}))
            self.assertEqual('RED',refs.verify(case,{'decision':'needs_review'}))
            self.assertEqual('RED',refs.verify(case,{'decision':'relevant','extra':True}))
            changed=copy.deepcopy(case);changed['reference_adoption']['original_reference']['relevant']=1
            self.assertFalse(refs.valid_reference(changed))
            self.assertEqual('AMBER',refs.verify(changed,{'decision':'relevant'}))
            self.assertFalse(old.valid_reference(case))

    def test_new_verifier_refuses_unadopted_and_old_cross_version_cases(self):
        record=self.adoption();case=record['cohorts']['qualification'][0]
        with self.assertRaises(ValueError):refs.plan_for(case,self.profile)
        with self.approved_pins():
            plan=refs.plan_for(case,self.profile);bundle=pipeline.freeze(plan)
            self.assertIn('clause_reference_v2.py',bundle['source_sha256_by_file'])
            self.assertEqual({refs.VERIFIER},{w['verifier'] for w in plan['workloads']})
            changed=copy.deepcopy(plan);changed['workloads'][0]['verifier']=old.VERIFIER
            with self.assertRaises(ValueError):pipeline.freeze(changed)
            actor=candidate_case(case)
            self.assertEqual({'id','origin','input'},set(actor))
            self.assertNotIn('reference_adoption',json.dumps(actor))

    def test_pipeline_grades_new_reference_without_live_transport(self):
        record=self.adoption();case=record['cohorts']['qualification'][2]
        with self.approved_pins():
            plan=refs.plan_for(case,self.profile);plan['workloads']=[plan['workloads'][0]]
            output=subprocess.CompletedProcess([],0,json.dumps({'answer':{'decision':'needs_review'}}))
            with patch.object(pipeline.subprocess,'run',return_value=output):
                report=pipeline.run(pipeline.freeze(plan))
            self.assertEqual('GREEN',report['trials'][0]['quality'])
            self.assertFalse(report['cells'][0]['eligible'])

    def test_raw_review_json_types_cannot_be_silently_normalized(self):
        raw=json.loads((self.root/refs.RAW_FILE).read_text())
        raw['cases'][0]['relevant']=1
        self.write(refs.RAW_FILE,raw)
        review=json.loads((self.root/refs.REVIEW_FILE).read_text())
        review['raw_submission_sha256']=self.pins[refs.RAW_FILE]
        self.write(refs.REVIEW_FILE,review)
        packet=json.loads((self.root/refs.PACKET_FILE).read_text())
        report=reference_review.assess([c for group in self.groups.values() for c in group],[packet],review)
        self.write(refs.SUMMARY_FILE,{'raw_submission_sha256':self.pins[refs.RAW_FILE],
                                    'report_sha256':benchmark.digest(report),'planned_cases':80})
        with self.assertRaises(ValueError):refs.propose()

    def test_removing_approval_pins_invalidates_an_existing_frozen_plan(self):
        record=self.adoption();case=record['cohorts']['qualification'][0]
        with self.approved_pins():bundle=pipeline.freeze(refs.plan_for(case,self.profile))
        with patch.object(pipeline.subprocess,'run') as worker:
            with self.assertRaises(ValueError):pipeline.run(bundle)
        worker.assert_not_called()


if __name__=='__main__':unittest.main()
