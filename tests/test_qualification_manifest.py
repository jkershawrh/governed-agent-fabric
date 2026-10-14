import ast
import unittest
from qualification_manifest import build, CLIENT


class QualificationBoundary(unittest.TestCase):
    def test_client_uses_only_private_model_service(self):
        tree = ast.parse(CLIENT)
        base = next(n for n in tree.body if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "base" for t in n.targets))
        self.assertEqual("http://granite-provider:8080", ast.literal_eval(base.value))

    def test_client_has_no_kubernetes_token_or_mutation_rbac(self):
        j = next(i for i in build()["items"] if i["kind"] == "Job")
        p = j["spec"]["template"]["spec"]
        self.assertFalse(p["automountServiceAccountToken"])
        self.assertEqual({"NetworkPolicy", "Job"}, {i["kind"] for i in build()["items"]})
        self.assertTrue(p["containers"][0]["volumeMounts"][0]["readOnly"])

    def test_credential_is_not_embedded_in_job(self):
        j = next(i for i in build()["items"] if i["kind"] == "Job")
        env = j["spec"]["template"]["spec"]["containers"][0]["env"][0]
        self.assertNotIn("value", env)
        self.assertEqual("model-api-key", env["valueFrom"]["secretKeyRef"]["name"])


if __name__ == "__main__":
    unittest.main()
