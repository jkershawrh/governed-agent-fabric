import unittest
from model_manifest import build, MODEL_REVISION, IMAGE


class ModelManifestContract(unittest.TestCase):
    def test_openshift_dns_target_port_is_allowed(self):
        n = next(o for o in build("folsom-agent-testbed", "nfs-storage")["items"] if o["kind"] == "NetworkPolicy" and o["metadata"]["name"] == "fetch-public-model")
        self.assertEqual({53,5353}, {p["port"] for p in n["spec"]["egress"][1]["ports"]})

    def test_fetch_overrides_product_offline_default_without_api_credentials(self):
        j = next(o for o in build("folsom-agent-testbed", "nfs-storage")["items"] if o["kind"] == "Job")
        env = {e["name"]: e for e in j["spec"]["template"]["spec"]["containers"][0]["env"]}
        self.assertEqual("0", env["HF_HUB_OFFLINE"]["value"])
        self.assertNotIn("VLLM_API_KEY", env)

    def test_only_owned_namespace_can_be_targeted(self):
        with self.assertRaises(ValueError):
            build("launchpad-model-candidate", "nfs-storage")

    def test_pinned_image_and_revision_are_identical_on_both_sites(self):
        self.assertIn("@sha256:", IMAGE)
        self.assertEqual(40, len(MODEL_REVISION))
        for sc in ["nfs-storage", "ocs-storagecluster-cephfs"]:
            objects = build("folsom-agent-testbed", sc)["items"]
            workload = next(o for o in objects if o["kind"] == "Deployment")
            self.assertEqual(IMAGE, workload["spec"]["template"]["spec"]["containers"][0]["image"])

    def test_serving_is_offline_and_token_is_a_secret_reference(self):
        d = next(o for o in build("folsom-agent-testbed", "nfs-storage")["items"] if o["kind"] == "Deployment")
        pod = d["spec"]["template"]["spec"]
        self.assertIs(pod["automountServiceAccountToken"], False)
        c = pod["containers"][0]
        env = {v["name"]: v for v in c["env"]}
        self.assertEqual("1", env["HF_HUB_OFFLINE"]["value"])
        self.assertIn("secretKeyRef", env["VLLM_API_KEY"]["valueFrom"])
        self.assertNotIn("--api-key", c["args"])
        self.assertNotIn("--disable-log-requests", c["args"])
        self.assertNotIn("--enable-log-requests", c["args"])

    def test_model_artifacts_are_read_only_to_serving(self):
        d = next(o for o in build("folsom-agent-testbed", "nfs-storage")["items"] if o["kind"] == "Deployment")
        mounts = d["spec"]["template"]["spec"]["containers"][0]["volumeMounts"]
        self.assertTrue(next(m for m in mounts if m["name"] == "models")["readOnly"])

    def test_scaffold_quota_is_bounded(self):
        q = next(o for o in build("folsom-agent-testbed", "nfs-storage")["items"] if o["kind"] == "ResourceQuota")
        self.assertEqual("10", q["spec"]["hard"]["requests.cpu"])
        self.assertEqual("24Gi", q["spec"]["hard"]["limits.memory"])


if __name__ == "__main__":
    unittest.main()
