import json
import unittest
from pathlib import Path


class NamespaceBoundaries(unittest.TestCase):
    def setUp(self):
        self.items = json.loads(Path("namespace.json").read_text())["items"]

    def test_all_namespaced_objects_stay_in_the_experiment(self):
        for item in self.items:
            if item["kind"] != "Namespace":
                self.assertEqual("folsom-agent-testbed", item["metadata"]["namespace"])

    def test_no_privileged_rbac_or_shared_workload_mutation(self):
        self.assertEqual({"Namespace", "ServiceAccount", "ResourceQuota", "NetworkPolicy"}, {i["kind"] for i in self.items})
        account = next(i for i in self.items if i["kind"] == "ServiceAccount")
        self.assertIs(account["automountServiceAccountToken"], False)

    def test_default_denies_ingress_and_egress(self):
        policy = next(i for i in self.items if i["kind"] == "NetworkPolicy")
        self.assertEqual(["Ingress", "Egress"], policy["spec"]["policyTypes"])
        self.assertNotIn("ingress", policy["spec"])
        self.assertNotIn("egress", policy["spec"])


if __name__ == "__main__":
    unittest.main()
