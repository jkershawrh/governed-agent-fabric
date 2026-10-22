"""Resume cannot relabel, retry, renew or shrink a qualification measurement."""

from datetime import datetime, timedelta, timezone
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch


RUNNER = Path(__file__).resolve().parents[1] / "qualifications/glm53-coding-cases/run_qualification.py"


def load_runner():
    spec = importlib.util.spec_from_file_location("qualification_resume_review", RUNNER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Clock(datetime):
    moment = datetime(2026, 10, 18, 12, tzinfo=timezone.utc)

    @classmethod
    def now(cls, tz=None):
        return cls.moment if tz is not None else cls.moment.replace(tzinfo=None)


class ResumeIntegrity(unittest.TestCase):
    def setUp(self):
        self.runner = load_runner()
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.corpus = Path(self.temporary.name) / "corpus"
        self.corpus.mkdir()
        self.calls = []
        self.make_corpus()
        Clock.moment = datetime(2026, 10, 18, 12, tzinfo=timezone.utc)
        self.patches = [
            patch.object(self.runner, "datetime", Clock),
            patch.object(self.runner, "_resolve_transport", self.transport),
            patch.object(self.runner, "_execute_case", self.execute),
            patch.object(self.runner, "execution_preflight", lambda: {"ok": True}, create=True),
        ]
        for item in self.patches:
            item.start()
            self.addCleanup(item.stop)

    @staticmethod
    def transport(url, model_id, credential_source="enmaas"):
        return {"base_url": url.rstrip("/"), "model_id": model_id, "api_key": "",
                "credential_source": "fixture:" + credential_source, "is_default": False,
                "credential_problem": None, "requires_credential": False}

    def make_corpus(self, count=1):
        rows = []
        for index in range(count):
            case_id = "fixture-" + str(index)
            case = self.corpus / "cases" / case_id
            (case / "workspace").mkdir(parents=True, exist_ok=True)
            (case / "workspace/input.txt").write_text("Fixture input\n")
            (case / "prompt.md").write_text("Answer the fixture.\n")
            (case / "verifier.py").write_text("raise SystemExit(0)\n")
            declaration = {"case_id": case_id, "verifier_mode": "response", "verifier_file": "verifier.py",
                           "verifier_sha256": self.runner._sha(case / "verifier.py"),
                           "prompt_sha256": self.runner._sha(case / "prompt.md"),
                           "workspace_files": {"input.txt": self.runner._sha(case / "workspace/input.txt")}}
            (case / "case.json").write_text(json.dumps(declaration))
            rows.append({"case_id": case_id, "category": "fixture",
                         "case_sha256": sha256(json.dumps(declaration, sort_keys=True).encode()).hexdigest()})
        manifest = {"schema_version": "fixture-corpus/v1", "capability": "fixture", "status": "frozen",
                    "total_cases_target": count, "cases": rows}
        (self.corpus / "manifest.json").write_text(json.dumps(manifest))
        return manifest

    def execute(self, case, row, artifact, hide_tests, model_call, verifier_mode="auto"):
        self.calls.append(row["case_id"])
        artifact.mkdir(parents=True, exist_ok=True)
        (artifact / "response.json").write_text(json.dumps({"verifier_mode": "response", "text": "Fixture answer"}))
        (artifact / "verifier.txt").write_text("PASS fixture\n")
        (artifact / "verifier-result.json").write_text(json.dumps({"exit_code": 0, "timed_out": False}))
        return {"case_id": row["case_id"], "category": row["category"], "outcome": "accepted",
                "verifier_mode": "response", "gateway_model": "fixture-model", "latency_ms": 1,
                "prompt_tokens": 1, "completion_tokens": 1}

    def args(self, *, resume=None, **changes):
        args = self.runner._parse_args(["--corpus", str(self.corpus), "--transport", "http://fixture.invalid/v1",
                                       "--model", "fixture-model"])
        args.resume = str(resume) if resume else None
        for key, value in changes.items():
            setattr(args, key, value)
        return args

    def fresh(self, **changes):
        result = self.runner.run_qualification(self.args(**changes))
        runs = list((self.corpus / "results").iterdir())
        self.assertEqual(len(runs), 1)
        return result, runs[0]

    @staticmethod
    def files(directory):
        return {str(path.relative_to(directory)): path.read_bytes() for path in directory.rglob("*") if path.is_file()}

    def test_sixty_case_gate_is_fifty_four_and_thirty_stays_twenty_seven(self):
        self.assertEqual(self.runner._minimum_accepted({"cases": list(range(60))}, True), 54)
        self.assertEqual(self.runner._minimum_accepted({"cases": list(range(30))}, True), 27)

    def test_threshold_never_accepts_a_declared_downgrade_or_invalid_denominator(self):
        for manifest in ({"cases": list(range(60)), "minimum_accepted": 27},
                         {"cases": list(range(20)), "minimum_accepted": True},
                         {"cases": list(range(20)), "minimum_accepted": 21},
                         {"cases": []}, {"cases": list(range(30)), "total_cases_target": 60}):
            with self.subTest(manifest=manifest), self.assertRaises(ValueError):
                self.runner._minimum_accepted(manifest, True)

    def test_preflight_rejects_duplicate_case_ids_before_model_calls(self):
        manifest = self.make_corpus()
        manifest["cases"] *= 2
        manifest["total_cases_target"] = 2
        (self.corpus / "manifest.json").write_text(json.dumps(manifest))
        self.assertFalse(self.runner.preflight(self.transport("http://fixture.invalid", "fixture-model"), self.corpus)["ok"])

    def test_preflight_rejects_partial_manifest_that_omits_a_frozen_case(self):
        manifest = self.make_corpus(2)
        manifest["cases"] = manifest["cases"][:1]
        manifest["total_cases_target"] = 1
        (self.corpus / "manifest.json").write_text(json.dumps(manifest))
        self.assertFalse(self.runner.preflight(self.transport("http://fixture.invalid", "fixture-model"), self.corpus)["ok"])

    def test_legacy_visible_artifacts_are_refused_without_relabel_or_write(self):
        run = self.corpus / "results/legacy"
        artifact = run / "cases/fixture-0"
        self.execute(None, {"case_id": "fixture-0", "category": "fixture"}, artifact, False, None)
        (run / "run-summary.json").write_text(json.dumps({"test_visibility": "visible", "observed_at": "2026-01-01T00:00:00Z"}))
        before = self.files(run)
        self.assertEqual(self.runner.run_qualification(self.args(resume=run)), 2)
        self.assertEqual(self.files(run), before)

    def test_legacy_reconstruction_requires_parent_checkpoint(self):
        artifact = self.corpus / "legacy-case"
        self.execute(None, {"case_id": "fixture-0", "category": "fixture"}, artifact, False, None)
        with self.assertRaises(ValueError):
            self.runner._reconstruct(artifact, True)

    def test_completed_resume_never_calls_again_or_renews_measurement_timestamps(self):
        code, run = self.fresh()
        self.assertEqual(code, 0)
        before = self.files(run)
        Clock.moment += timedelta(days=1)
        self.assertEqual(self.runner.run_qualification(self.args(resume=run)), 0)
        self.assertEqual(self.calls, ["fixture-0"])
        self.assertEqual(self.files(run), before)

    def test_completed_transport_failure_is_retained_and_never_retried(self):
        def failed(case, row, artifact, *args, **kwargs):
            self.calls.append(row["case_id"])
            artifact.mkdir(parents=True, exist_ok=True)
            return {"case_id": row["case_id"], "category": row["category"], "outcome": "transport_error",
                    "verifier_mode": "response", "error": "Fixture transport failure"}
        with patch.object(self.runner, "_execute_case", failed):
            code, run = self.fresh()
            before = self.files(run)
            self.assertEqual(code, 1)
            self.assertEqual(self.runner.run_qualification(self.args(resume=run)), 1)
            self.assertEqual(self.calls, ["fixture-0"])
            self.assertEqual(self.files(run), before)

    def test_changed_model_transport_credential_source_visibility_or_mode_is_refused(self):
        _, run = self.fresh()
        before = self.files(run)
        for changes in ({"model": "other-model"}, {"transport": "http://other.invalid/v1"},
                        {"credential_source": "racmaas"}, {"visible_tests": True}, {"verifier_mode": "code"}):
            with self.subTest(changes=changes):
                self.assertEqual(self.runner.run_qualification(self.args(resume=run, **changes)), 2)
                self.assertEqual(self.files(run), before)
        self.assertEqual(self.calls, ["fixture-0"])

    def test_changed_runner_budget_is_refused_before_any_reuse(self):
        _, run = self.fresh()
        with patch.object(self.runner, "MAX_TOKENS", self.runner.MAX_TOKENS + 1):
            self.assertEqual(self.runner.run_qualification(self.args(resume=run)), 2)
        self.assertEqual(self.calls, ["fixture-0"])

    def test_changed_corpus_materials_are_refused_even_when_redigested(self):
        _, run = self.fresh()
        case = self.corpus / "cases/fixture-0"
        (case / "prompt.md").write_text("A different frozen prompt.\n")
        declaration = json.loads((case / "case.json").read_text())
        declaration["prompt_sha256"] = self.runner._sha(case / "prompt.md")
        (case / "case.json").write_text(json.dumps(declaration))
        manifest = json.loads((self.corpus / "manifest.json").read_text())
        manifest["cases"][0]["case_sha256"] = sha256(json.dumps(declaration, sort_keys=True).encode()).hexdigest()
        (self.corpus / "manifest.json").write_text(json.dumps(manifest))
        self.assertEqual(self.runner.run_qualification(self.args(resume=run)), 2)
        self.assertEqual(self.calls, ["fixture-0"])

    def test_tampered_completed_evidence_and_expired_run_are_refused(self):
        _, run = self.fresh()
        evidence = run / "cases/fixture-0/verifier.txt"
        original = evidence.read_bytes()
        evidence.write_text("Different evidence\n")
        self.assertEqual(self.runner.run_qualification(self.args(resume=run)), 2)
        evidence.write_bytes(original)
        Clock.moment += timedelta(days=8)
        self.assertEqual(self.runner.run_qualification(self.args(resume=run)), 2)
        self.assertEqual(self.calls, ["fixture-0"])

    def test_partial_or_wrong_case_outcomes_cannot_pass(self):
        def wrong(case, row, artifact, *args, **kwargs):
            result = self.execute(case, row, artifact, *args, **kwargs)
            result["case_id"] = "a-different-case"
            return result
        with patch.object(self.runner, "_execute_case", wrong):
            self.assertEqual(self.runner.run_qualification(self.args()), 2)

    def test_interrupted_attempt_is_uncertain_and_not_retried(self):
        def interrupted(*args, **kwargs):
            self.calls.append("interrupted")
            raise KeyboardInterrupt
        with patch.object(self.runner, "_execute_case", interrupted), self.assertRaises(KeyboardInterrupt):
            self.runner.run_qualification(self.args())
        run = next((self.corpus / "results").iterdir())
        before = self.files(run)
        self.assertEqual(self.runner.run_qualification(self.args(resume=run)), 2)
        self.assertEqual(self.calls, ["interrupted"])
        self.assertEqual(self.files(run), before)

    def test_resume_after_sealed_case_runs_only_unattempted_cases(self):
        self.make_corpus(2)
        write = self.runner._write_checkpoint
        def stop_after_seal(directory, payload):
            write(directory, payload)
            if (payload["cases"]["fixture-0"]["status"] == "completed"
                    and payload["cases"]["fixture-1"]["status"] == "not_started"):
                raise KeyboardInterrupt
        with patch.object(self.runner, "_write_checkpoint", stop_after_seal), self.assertRaises(KeyboardInterrupt):
            self.runner.run_qualification(self.args())
        run = next((self.corpus / "results").iterdir())
        initial = json.loads((run / self.runner.CHECKPOINT_FILENAME).read_text())["payload"]
        Clock.moment += timedelta(days=1)
        self.assertEqual(self.runner.run_qualification(self.args(resume=run)), 0)
        final = json.loads((run / self.runner.CHECKPOINT_FILENAME).read_text())["payload"]
        self.assertEqual(self.calls, ["fixture-0", "fixture-1"])
        self.assertEqual(final["cases"]["fixture-0"], initial["cases"]["fixture-0"])
        self.assertEqual(final["observed_at"], initial["observed_at"])
        self.assertEqual(final["expires_at"], initial["expires_at"])

    def test_concurrent_run_owner_prevents_second_resume(self):
        import fcntl
        _, run = self.fresh()
        before = self.files(run)
        with (run / ".run.lock").open("r+") as lease:
            fcntl.flock(lease.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.assertEqual(self.runner.run_qualification(self.args(resume=run)), 2)
        self.assertEqual(self.files(run), before)
        self.assertEqual(self.calls, ["fixture-0"])

    def test_execution_preflight_failure_does_not_consume_case_attempt(self):
        with patch.object(self.runner, "execution_preflight", lambda: {"ok": False}):
            code, run = self.fresh()
        self.assertEqual(code, 2)
        self.assertEqual(self.calls, [])
        checkpoint = json.loads((run / self.runner.CHECKPOINT_FILENAME).read_text())["payload"]
        self.assertEqual(checkpoint["cases"]["fixture-0"]["status"], "not_started")
        self.assertEqual(self.runner.run_qualification(self.args(resume=run)), 0)
        self.assertEqual(self.calls, ["fixture-0"])

    def test_coding_pass_is_provisional_exit_three_without_export_or_import(self):
        with (patch.object(self.runner, "ROOT", self.corpus.resolve()),
              patch.object(self.runner, "preflight", lambda *a: {"ok": True, "cases": 1, "status": "frozen", "problems": []}),
              patch.object(self.runner, "_scope", lambda *a: {"judge_revision": self.runner.JUDGE_REVISION}),
              patch.object(self.runner.urllib.request, "urlopen", side_effect=AssertionError("No import/network allowed"))):
            code, run = self.fresh()
            self.assertEqual(code, 3)
            summary = json.loads((run / "run-summary.json").read_text())
            self.assertEqual(summary["quality"], "provisional")
            self.assertEqual(summary["measurement_quality"], "passed")
            self.assertEqual(summary["qualification_status"], "not_qualified")
            self.assertTrue(summary["qualification_export_blocked"])
            self.assertFalse(any((run / name).exists() for name in ("record.json", "receipt.json", "import-result.json")))
            before = self.files(run)
            self.assertEqual(self.runner.run_qualification(self.args(resume=run)), 3)
            self.assertEqual(self.files(run), before)
            self.assertEqual(self.calls, ["fixture-0"])

    def test_integrity_failure_vetoes_ninety_percent_response_aggregate(self):
        self.make_corpus(10)
        def invalid(case, row, artifact, *args, **kwargs):
            record = self.execute(case, row, artifact, *args, **kwargs)
            if row["case_id"] == "fixture-9":
                record["outcome"] = "integrity_error_fixture"
            return record
        with patch.object(self.runner, "_execute_case", invalid):
            code, run = self.fresh()
        self.assertEqual(code, 1)
        summary = json.loads((run / "run-summary.json").read_text())
        self.assertEqual(summary["measurement_quality"], "failed")
        self.assertEqual(summary["integrity_failures"], 1)

    def test_inflight_material_change_never_seals_a_passing_outcome(self):
        def drift(case, row, artifact, *args, **kwargs):
            record = self.execute(case, row, artifact, *args, **kwargs)
            (case / "prompt.md").write_text("Changed during the attempted measurement\n")
            return record
        with patch.object(self.runner, "_execute_case", drift):
            code, run = self.fresh()
        self.assertEqual(code, 2)
        self.assertFalse((run / "run-summary.json").exists())
        checkpoint = json.loads((run / self.runner.CHECKPOINT_FILENAME).read_text())["payload"]
        self.assertEqual(checkpoint["cases"]["fixture-0"]["status"], "running")

    def test_endpoint_with_embedded_credentials_is_refused_before_checkpoint(self):
        code = self.runner.run_qualification(self.args(transport="https://owner:secret@fixture.invalid/v1"))
        self.assertEqual(code, 2)
        self.assertEqual(self.calls, [])
        self.assertFalse((self.corpus / "results").exists())


    def configure_case_modes(self, modes):
        manifest = self.make_corpus(len(modes))
        for index, mode in enumerate(modes):
            case = self.corpus / 'cases' / ('fixture-' + str(index))
            declaration = json.loads((case / 'case.json').read_text())
            declaration['verifier_mode'] = mode
            if mode == 'code':
                (case / 'workspace/widget.py').write_text('def widget():\n    return 1\n')
                (case / 'workspace/test_widget.py').write_text('from widget import widget\n\ndef test_widget():\n    assert widget() == 2\n')
                for name in ('widget.py', 'test_widget.py'):
                    declaration['workspace_files'][name] = self.runner._sha(case / 'workspace' / name)
                (case / 'verifier.sh').write_text('python -m pytest -q\n')
                declaration['verifier_file'] = 'verifier.sh'
                declaration['verifier_sha256'] = self.runner._sha(case / 'verifier.sh')
            (case / 'case.json').write_text(json.dumps(declaration))
            manifest['cases'][index]['case_sha256'] = sha256(json.dumps(declaration, sort_keys=True).encode()).hexdigest()
        (self.corpus / 'manifest.json').write_text(json.dumps(manifest))

    def assert_effective_code_boundary(self, *, forced='auto', misleading_response=False):
        def execute(case, row, artifact, hide_tests, model_call, verifier_mode='auto'):
            record = self.execute(case, row, artifact, hide_tests, model_call, verifier_mode)
            declared = self.runner._case_verifier_mode(json.loads((case / 'case.json').read_text()))
            effective = forced if forced != 'auto' else declared
            record['verifier_mode'] = 'response' if misleading_response else effective
            if record['verifier_mode'] == 'code':
                record['tests_hidden'] = hide_tests
            return record
        with patch.object(self.runner, '_execute_case', execute):
            code, run = self.fresh(verifier_mode=forced)
            self.assertEqual(code, 3)
            summary = json.loads((run / 'run-summary.json').read_text())
            checkpoint = json.loads((run / self.runner.CHECKPOINT_FILENAME).read_text())['payload']
            expected_modes = checkpoint['contract']['effective_verifier_modes']
            self.assertIn('code', expected_modes.values())
            self.assertEqual(summary['effective_verifier_modes'], expected_modes)
            expected_counts = {mode: list(expected_modes.values()).count(mode) for mode in set(expected_modes.values())}
            self.assertEqual(summary['verifier_modes'], expected_counts)
            if misleading_response:
                self.assertEqual(summary['reported_verifier_modes'], {'response': len(expected_modes)})
                self.assertIn('source-in-context', summary['interface'])
                self.assertNotIn('no code is applied', summary['interface'])
            self.assertTrue(summary['requires_independent_code_supervisor'])
            self.assertEqual(summary['quality'], 'provisional')
            self.assertEqual(summary['qualification_status'], 'not_qualified')
            self.assertEqual(summary['measurement_quality'], 'passed')
            self.assertTrue(summary['qualification_export_blocked'])
            self.assertFalse(any((run / name).exists() for name in ('record.json', 'receipt.json', 'import-result.json')))
            before = self.files(run)
            attempted = list(self.calls)
            self.assertEqual(self.runner.run_qualification(self.args(resume=run, verifier_mode=forced)), 3)
            self.assertEqual(self.calls, attempted)
            self.assertEqual(self.files(run), before)

    def test_custom_auto_code_stays_provisional_and_replays_three(self):
        self.configure_case_modes(['code'])
        self.assert_effective_code_boundary()

    def test_forced_code_response_corpus_stays_provisional_and_replays_three(self):
        self.assert_effective_code_boundary(forced='code')

    def test_mixed_custom_modes_stay_provisional_and_replay_three(self):
        self.configure_case_modes(['code', 'response'])
        self.assert_effective_code_boundary()

    def test_declared_code_cannot_be_weakened_by_returned_response_mode(self):
        self.configure_case_modes(['code'])
        self.assert_effective_code_boundary(misleading_response=True)



if __name__ == "__main__":
    unittest.main()
