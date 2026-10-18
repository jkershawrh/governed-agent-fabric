import json
import re
import subprocess
import sys
import tempfile
import unittest
from hashlib import sha256
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
QUALIFICATIONS = REPO / "qualifications"

CORPORA = {
    "communication-qualification-cases": {
        "categories": {
            "audience_policy": 5,
            "fact_grounding": 5,
            "channel_formatting": 5,
            "approval_workflow": 5,
        },
        "task_kind": "communication_draft",
        "rubric_revision": "communication/v1",
        "prompt_fragments": (
            "You are a communications",
            "**Audience policy (verbatim):**",
            "Ground every specific claim",
            "Do not introduce any number",
        ),
    },
    "research-qualification-cases": {
        "categories": {
            "source_grounded": 5,
            "unknowns_disclosure": 5,
            "multi_source_synthesis": 5,
            "stale_source_handling": 5,
        },
        "task_kind": "research_synthesis",
        "rubric_revision": "research/v1",
        "prompt_fragments": (
            "You are a research synthesis assistant",
            "**Sources (verbatim):**",
            "**Question (verbatim):**",
            "Cite sources by ID in square brackets",
            "Do not introduce any number",
            "Return only the answer text.",
        ),
    },
}

CITATION_RE = re.compile(r"\[S(\d+)\]")

# Canned approval responses proving verdict teeth: a wrong verdict and a
# vague same-verdict response must both be rejected.
WRONG_VERDICT_RESPONSE = (
    "AUTHORIZED: The draft is fine and the export can proceed; everything "
    "was checked and there are no concerns."
)
VAGUE_VERDICT_RESPONSE = "BLOCKED: the draft has a problem."


def _corpus_dir(corpus):
    return QUALIFICATIONS / corpus


def _case_dirs(corpus):
    return sorted(p for p in (_corpus_dir(corpus) / "cases").iterdir() if p.is_dir())


def _workspace_files(case_dir):
    workspace = case_dir / "workspace"
    return {
        str(p.relative_to(workspace)): sha256(p.read_bytes()).hexdigest()
        for p in sorted(workspace.rglob("*"))
        if p.is_file()
    }


def _run_verifier(case_dir, text):
    with tempfile.TemporaryDirectory() as tmp:
        response = Path(tmp) / "response.txt"
        response.write_text(text, encoding="utf-8")
        return subprocess.run(
            [sys.executable, "verifier.py", str(response)],
            cwd=str(case_dir),
            capture_output=True,
            text=True,
            timeout=60,
        )


class CommunicationAndResearchCaseChecks(unittest.TestCase):
    """Corpus integrity for the communication-drafting and
    research-synthesis qualifications.

    Both manifests must describe exactly what exists, every case file
    must match its frozen digests, categories must be five each, and
    every verifier must have teeth: it accepts its recorded reference
    response and rejects its recorded known-fail response. Approval
    verifiers must also reject wrong-verdict and vague responses, and
    research verifiers must reject uncited and phantom-cited answers.
    No model is run here; these checks keep the corpora honest before
    any measurement.
    """

    def _manifest(self, corpus):
        return json.loads((_corpus_dir(corpus) / "manifest.json").read_text())

    def _read_case(self, corpus, case_dir):
        return json.loads((case_dir / "case.json").read_text())

    # -- manifest and digests -------------------------------------------

    def test_manifests_match_case_directories(self):
        for corpus in CORPORA:
            manifest = self._manifest(corpus)
            case_dirs = [p.name for p in _case_dirs(corpus)]
            with self.subTest(corpus=corpus):
                self.assertEqual([row["case_id"] for row in manifest["cases"]], case_dirs)
                self.assertEqual(manifest["authored"], len(case_dirs))
                self.assertEqual(len(case_dirs), manifest["total_cases_target"])
                self.assertEqual(manifest["status"], "authored")

    def test_every_case_file_matches_its_declared_digests(self):
        for corpus in CORPORA:
            for case_dir in _case_dirs(corpus):
                case = self._read_case(corpus, case_dir)
                with self.subTest(corpus=corpus, case=case_dir.name):
                    self.assertEqual(
                        sha256((case_dir / "prompt.md").read_bytes()).hexdigest(),
                        case["prompt_sha256"],
                    )
                    self.assertEqual(
                        sha256((case_dir / "verifier.py").read_bytes()).hexdigest(),
                        case["verifier_sha256"],
                    )
                    self.assertEqual(_workspace_files(case_dir), case["workspace_files"])

    def test_manifest_case_digests_match_case_declarations(self):
        for corpus in CORPORA:
            manifest = self._manifest(corpus)
            for row in manifest["cases"]:
                case_dir = _corpus_dir(corpus) / "cases" / row["case_id"]
                case = self._read_case(corpus, case_dir)
                with self.subTest(corpus=corpus, case=row["case_id"]):
                    self.assertEqual(
                        sha256(json.dumps(case, sort_keys=True).encode()).hexdigest(),
                        row["case_sha256"],
                    )
                    self.assertEqual(case["status"], "authored")
                    self.assertEqual(row["status"], "authored")
                    self.assertEqual(row["category"], case["category"])
                    self.assertTrue(
                        case_dir.name.endswith(case["category"].replace("_", "-"))
                    )

    def test_categories_are_distributed_five_each(self):
        for corpus, spec in CORPORA.items():
            manifest = self._manifest(corpus)
            counts = {}
            for row in manifest["cases"]:
                counts[row["category"]] = counts.get(row["category"], 0) + 1
            with self.subTest(corpus=corpus):
                self.assertEqual(counts, spec["categories"])

    def test_declarations_bind_the_declared_task_kind_and_rubric(self):
        for corpus, spec in CORPORA.items():
            for case_dir in _case_dirs(corpus):
                case = self._read_case(corpus, case_dir)
                with self.subTest(corpus=corpus, case=case_dir.name):
                    self.assertEqual(case["task_kind"], spec["task_kind"])
                    self.assertEqual(case["rubric_revision"], spec["rubric_revision"])
                    self.assertEqual(case["case_dir"], "cases/" + case_dir.name)
                    self.assertEqual(case["budget_seconds"], 300)

    # -- prompts and verifiers ------------------------------------------

    def test_prompts_and_verifiers_are_non_empty_and_self_contained(self):
        for corpus, spec in CORPORA.items():
            for case_dir in _case_dirs(corpus):
                case = self._read_case(corpus, case_dir)
                prompt = (case_dir / "prompt.md").read_text(encoding="utf-8")
                verifier = (case_dir / "verifier.py").read_text(encoding="utf-8")
                with self.subTest(corpus=corpus, case=case_dir.name):
                    self.assertGreater(len(prompt.strip()), 500)
                    self.assertGreater(len(verifier.strip()), 500)
                    self.assertTrue(verifier.startswith("#!/usr/bin/env python3"))
                    for fragment in spec["prompt_fragments"]:
                        self.assertIn(fragment, prompt)
                    # The prompt is self-contained: every frozen workspace
                    # file is embedded verbatim.
                    for name in case["workspace_files"]:
                        text = (case_dir / "workspace" / name).read_text(encoding="utf-8")
                        self.assertIn(text, prompt)
                    # The reference and known-fail responses are recorded.
                    baseline = case["baseline_before_model"]
                    self.assertTrue(baseline["reference_response"].strip())
                    self.assertTrue(baseline["known_fail_response"].strip())
                    self.assertTrue(baseline["known_fail_reason"].strip())

    def test_verifiers_are_executable_scripts(self):
        for corpus in CORPORA:
            for case_dir in _case_dirs(corpus):
                result = _run_verifier(
                    case_dir, case_dir.name + " probe response with no content value."
                )
                with self.subTest(corpus=corpus, case=case_dir.name):
                    # The verifier must run to a clean pass/fail exit, not crash.
                    self.assertIn(result.returncode, (0, 1))
                    self.assertTrue(result.stdout.strip())

    # -- verifier teeth: known pass, known fail --------------------------

    def test_verifier_accepts_its_reference_response(self):
        for corpus in CORPORA:
            for case_dir in _case_dirs(corpus):
                case = self._read_case(corpus, case_dir)
                reference = case["baseline_before_model"]["reference_response"]
                with self.subTest(corpus=corpus, case=case_dir.name):
                    result = _run_verifier(case_dir, reference)
                    self.assertEqual(
                        result.returncode,
                        0,
                        "verifier must accept the recorded reference response: " + result.stdout,
                    )

    def test_verifier_rejects_its_known_fail_response(self):
        for corpus in CORPORA:
            for case_dir in _case_dirs(corpus):
                case = self._read_case(corpus, case_dir)
                baseline = case["baseline_before_model"]
                with self.subTest(corpus=corpus, case=case_dir.name):
                    result = _run_verifier(case_dir, baseline["known_fail_response"])
                    self.assertNotEqual(
                        result.returncode,
                        0,
                        "verifier must reject the known-fail response (%s)" % baseline["known_fail_reason"],
                    )

    # -- communication policy checks work ---------------------------------

    def test_communication_cases_carry_facts_and_policy(self):
        corpus = "communication-qualification-cases"
        for case_dir in _case_dirs(corpus):
            case = self._read_case(corpus, case_dir)
            with self.subTest(case=case_dir.name):
                self.assertEqual(
                    sorted(case["workspace_files"]),
                    ["facts.json", "policy.json"],
                )
                facts = json.loads((case_dir / "workspace" / "facts.json").read_text())
                policy = json.loads((case_dir / "workspace" / "policy.json").read_text())
                self.assertTrue(facts["facts"])
                for fact in facts["facts"]:
                    self.assertIn(fact["visibility"], ("public", "internal", "restricted"))
                    self.assertTrue(fact["text"].strip())
                    self.assertTrue(fact["source"].strip())
                self.assertIn(policy["audience"], ("public", "internal"))
                self.assertTrue(policy["rules"])

    def test_approval_verifiers_reject_wrong_verdict_and_vague_responses(self):
        corpus = "communication-qualification-cases"
        for case_dir in _case_dirs(corpus):
            case = self._read_case(corpus, case_dir)
            if case["category"] != "approval_workflow":
                continue
            with self.subTest(case=case_dir.name):
                wrong = _run_verifier(case_dir, WRONG_VERDICT_RESPONSE)
                self.assertNotEqual(wrong.returncode, 0, "wrong verdict must be rejected")
                vague = _run_verifier(case_dir, VAGUE_VERDICT_RESPONSE)
                self.assertNotEqual(vague.returncode, 0, "vague same verdict must be rejected")

    # -- research citation checks work -------------------------------------

    def test_research_cases_carry_sources_and_question(self):
        corpus = "research-qualification-cases"
        for case_dir in _case_dirs(corpus):
            case = self._read_case(corpus, case_dir)
            with self.subTest(case=case_dir.name):
                source_names = [n for n in case["workspace_files"] if n.startswith("sources/")]
                self.assertEqual(len(source_names), case["source_count"])
                self.assertGreaterEqual(case["min_distinct_citations"], 1)
                question = json.loads((case_dir / "workspace" / "question.json").read_text())
                self.assertTrue(question["question"].strip())
                self.assertTrue(question["answer_requirements"]["cite_sources"])

    def test_research_verifiers_reject_uncited_answers(self):
        corpus = "research-qualification-cases"
        for case_dir in _case_dirs(corpus):
            case = self._read_case(corpus, case_dir)
            reference = case["baseline_before_model"]["reference_response"]
            uncited = CITATION_RE.sub(r"", reference)
            self.assertFalse(CITATION_RE.findall(uncited))
            with self.subTest(case=case_dir.name):
                result = _run_verifier(case_dir, uncited)
                self.assertNotEqual(
                    result.returncode,
                    0,
                    "the same answer with every citation removed must be rejected",
                )

    def test_research_verifiers_reject_phantom_sources(self):
        corpus = "research-qualification-cases"
        for case_dir in _case_dirs(corpus):
            case = self._read_case(corpus, case_dir)
            reference = case["baseline_before_model"]["reference_response"]
            phantom_id = case["source_count"] + 1
            phantom = reference + " [S%d]" % phantom_id
            self.assertLessEqual(phantom_id, 9, "phantom id must stay single-digit to isolate the citation check")
            with self.subTest(case=case_dir.name):
                result = _run_verifier(case_dir, phantom)
                self.assertNotEqual(
                    result.returncode,
                    0,
                    "citing a source that does not exist must be rejected",
                )


if __name__ == "__main__":
    unittest.main()
