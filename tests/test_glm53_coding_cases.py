import json
import subprocess
import unittest
from hashlib import sha256
from pathlib import Path

CORPUS = Path(__file__).resolve().parents[1] / "qualifications" / "glm53-coding-cases"


class Glm53CodingCaseChecks(unittest.TestCase):
    """Corpus integrity for the GLM 5.3 coding qualification.

    Every case must be failing-first at baseline, its files must match the
    frozen digests, and the manifest must describe exactly what exists. No
    model is run here; these checks keep the corpus honest before any
    measurement.
    """

    def test_manifest_matches_authored_cases(self):
        manifest = json.loads((CORPUS / "manifest.json").read_text())
        case_dirs = sorted(p.name for p in (CORPUS / "cases").iterdir() if p.is_dir())
        self.assertEqual([row["case_id"] for row in manifest["cases"]], case_dirs)
        self.assertEqual(manifest["authored"], len(case_dirs))
        self.assertLessEqual(len(case_dirs), manifest["total_cases_target"])

    def test_every_case_file_matches_its_declared_digests(self):
        for case_dir in sorted((CORPUS / "cases").iterdir()):
            if not case_dir.is_dir():
                continue
            case = json.loads((case_dir / "case.json").read_text())
            with self.subTest(case=case_dir.name):
                self.assertEqual(
                    sha256((case_dir / "prompt.md").read_bytes()).hexdigest(), case["prompt_sha256"]
                )
                self.assertEqual(
                    sha256((case_dir / "verifier.sh").read_bytes()).hexdigest(), case["verifier_sha256"]
                )
                actual = {
                    p.name: sha256(p.read_bytes()).hexdigest()
                    for p in sorted((case_dir / "workspace").iterdir())
                    if p.is_file()
                }
                self.assertEqual(actual, case["workspace_files"])

    def test_manifest_case_digests_match_case_declarations(self):
        manifest = json.loads((CORPUS / "manifest.json").read_text())
        for row in manifest["cases"]:
            case_dir = CORPUS / "cases" / row["case_id"]
            case = json.loads((case_dir / "case.json").read_text())
            with self.subTest(case=row["case_id"]):
                self.assertEqual(
                    sha256(json.dumps(case, sort_keys=True).encode()).hexdigest(), row["case_sha256"]
                )
                self.assertEqual(case["status"], "authored")

    def test_every_case_is_failing_first_at_baseline(self):
        for case_dir in sorted((CORPUS / "cases").iterdir()):
            if not case_dir.is_dir():
                continue
            with self.subTest(case=case_dir.name):
                result = subprocess.run(
                    ["python3", "-m", "pytest", "-q"],
                    cwd=case_dir / "workspace",
                    capture_output=True,
                    text=True,
                    timeout=120,
                )
                self.assertNotEqual(
                    result.returncode,
                    0,
                    "corpus case must be RED at baseline; a green baseline case is not failing-first",
                )


if __name__ == "__main__":
    unittest.main()
