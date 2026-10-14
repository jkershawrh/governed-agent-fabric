"""Pinned, isolated model manifests. No credential values are rendered."""
import argparse
import json
from pathlib import Path

MODEL_REVISION = "de37a2ed8ca9d5998813abd8e379b6a5d1aee87c"
MODEL_REPO = "ibm-granite/granite-3.2-2b-instruct"
IMAGE = "registry.redhat.io/rhaii/vllm-cpu-rhel9@sha256:cf6577f6d526561651df5390aad916c53820a18a1659e3fb39c1c5a62aef0e3c"
CONFIG_SHA256 = "ce9e21d937e1d40c31383d0cb832f43eb97a62f30b3da801fcc8575b011f1551"

FETCH = '''import hashlib,json,pathlib
from huggingface_hub import snapshot_download
p=pathlib.Path("/models/granite")
snapshot_download(repo_id="ibm-granite/granite-3.2-2b-instruct",revision="de37a2ed8ca9d5998813abd8e379b6a5d1aee87c",local_dir=str(p),allow_patterns=["*.json","*.safetensors","*.txt"])
assert hashlib.sha256((p/"config.json").read_bytes()).hexdigest()=="ce9e21d937e1d40c31383d0cb832f43eb97a62f30b3da801fcc8575b011f1551","configuration digest mismatch"
files=[]
for f in sorted(p.iterdir()):
 if not f.is_file() or f.name.startswith(".") or f.name=="artifact-manifest.json":continue
 h=hashlib.sha256()
 with f.open("rb") as stream:
  for block in iter(lambda:stream.read(1024*1024),b""):h.update(block)
 files.append({"name":f.name,"bytes":f.stat().st_size,"sha256":h.hexdigest()})
assert any(x["name"].endswith(".safetensors") for x in files),"weights missing"
manifest={"repo":"ibm-granite/granite-3.2-2b-instruct","revision":"de37a2ed8ca9d5998813abd8e379b6a5d1aee87c","files":files}
manifest["artifact_sha256"]=hashlib.sha256(json.dumps(manifest,sort_keys=True,separators=(",",":")).encode()).hexdigest()
(p/"artifact-manifest.json").write_text(json.dumps(manifest,sort_keys=True))
print("MODEL_MANIFEST "+json.dumps(manifest,sort_keys=True))
'''


def build(namespace, storage_class):
    if namespace != "folsom-agent-testbed":
        raise ValueError("only the isolated testbed namespace is allowed")
    def obj(kind, name, spec, api="v1"):
        return {"apiVersion": api, "kind": kind, "metadata": {"name": name, "namespace": namespace,
                "labels": {"app.kubernetes.io/part-of": "folsom-agent-testbed"}}, "spec": spec}
    job = obj("Job", "model-fetch", {"backoffLimit": 0, "activeDeadlineSeconds": 1800,
        "template": {"metadata": {"labels": {"role": "model-fetch"}}, "spec": {
            "restartPolicy": "Never", "serviceAccountName": "testbed-reader", "automountServiceAccountToken": False,
            "containers": [{"name": "fetch", "image": IMAGE, "command": ["python", "-c", FETCH],
                "env": [{"name": "HF_HOME", "value": "/models/hf-cache"}, {"name": "HF_HUB_OFFLINE", "value": "0"},
                        {"name": "TRANSFORMERS_OFFLINE", "value": "0"}, {"name": "HF_HUB_DISABLE_XET", "value": "1"},
                        {"name": "HF_HUB_DISABLE_TELEMETRY", "value": "1"}],
                "resources": {"requests": {"cpu": "1", "memory": "2Gi"}, "limits": {"cpu": "2", "memory": "4Gi"}},
                "securityContext": {"allowPrivilegeEscalation": False, "capabilities": {"drop": ["ALL"]}},
                "volumeMounts": [{"name": "models", "mountPath": "/models"}]}],
            "volumes": [{"name": "models", "persistentVolumeClaim": {"claimName": "granite-model"}}]}}}, "batch/v1")
    serving = obj("Deployment", "granite-provider", {"replicas": 1,
        "selector": {"matchLabels": {"role": "granite-provider"}}, "strategy": {"type": "Recreate"},
        "template": {"metadata": {"labels": {"role": "granite-provider"}}, "spec": {
            "serviceAccountName": "testbed-reader", "automountServiceAccountToken": False,
            "initContainers": [{"name": "model-ready", "image": IMAGE,
                "command": ["python", "-c", "import pathlib,time,json; p=pathlib.Path('/models/granite/artifact-manifest.json');\nwhile not p.exists(): time.sleep(5)\nm=json.loads(p.read_text()); assert m['revision']=='" + MODEL_REVISION + "'"],
                "resources": {"requests": {"cpu": "50m", "memory": "64Mi"}, "limits": {"cpu": "500m", "memory": "256Mi"}},
                "securityContext": {"allowPrivilegeEscalation": False, "capabilities": {"drop": ["ALL"]}},
                "volumeMounts": [{"name": "models", "mountPath": "/models", "readOnly": True}]}],
            "containers": [{"name": "model-server", "image": IMAGE, "command": ["vllm", "serve"],
                "args": ["/models/granite", "--served-model-name", "granite-2b-cpu", "--host", "0.0.0.0", "--port", "8080",
                         "--dtype", "bfloat16", "--max-model-len", "2048", "--max-num-seqs", "4"],
                "env": [{"name": "VLLM_API_KEY", "valueFrom": {"secretKeyRef": {"name": "model-api-key", "key": "key"}}},
                        {"name": "HF_HUB_OFFLINE", "value": "1"}, {"name": "TRANSFORMERS_OFFLINE", "value": "1"},
                        {"name": "VLLM_CPU_KVCACHE_SPACE", "value": "4"}, {"name": "VLLM_CPU_OMP_THREADS_BIND", "value": "auto"},
                        {"name": "OMP_NUM_THREADS", "value": "8"}, {"name": "VLLM_NO_USAGE_STATS", "value": "1"}],
                "ports": [{"name": "http", "containerPort": 8080}],
                "startupProbe": {"httpGet": {"path": "/health", "port": 8080}, "periodSeconds": 10, "failureThreshold": 90},
                "readinessProbe": {"httpGet": {"path": "/health", "port": 8080}, "periodSeconds": 10},
                "resources": {"requests": {"cpu": "8", "memory": "16Gi"}, "limits": {"cpu": "8", "memory": "16Gi"}},
                "securityContext": {"allowPrivilegeEscalation": False, "capabilities": {"drop": ["ALL"]}},
                "volumeMounts": [{"name": "models", "mountPath": "/models", "readOnly": True}, {"name": "shm", "mountPath": "/dev/shm"}]}],
            "volumes": [{"name": "models", "persistentVolumeClaim": {"claimName": "granite-model"}},
                        {"name": "shm", "emptyDir": {"medium": "Memory", "sizeLimit": "2Gi"}}]}}}, "apps/v1")
    network = obj("NetworkPolicy", "fetch-public-model", {"podSelector": {"matchLabels": {"role": "model-fetch"}},
        "policyTypes": ["Egress"], "egress": [{"ports": [{"protocol": "TCP", "port": 443}]},
            {"ports": [{"protocol": "UDP", "port": 53}, {"protocol": "TCP", "port": 53},
                       {"protocol": "UDP", "port": 5353}, {"protocol": "TCP", "port": 5353}]}]}, "networking.k8s.io/v1")
    ingress = obj("NetworkPolicy", "provider-qualified-clients", {"podSelector": {"matchLabels": {"role": "granite-provider"}},
        "policyTypes": ["Ingress"], "ingress": [{"from": [{"podSelector": {"matchLabels": {"role": "qualification-client"}}}],
            "ports": [{"protocol": "TCP", "port": 8080}]}]}, "networking.k8s.io/v1")
    items = [obj("ResourceQuota", "testbed-budget", {"hard": {"requests.cpu": "10", "requests.memory": "20Gi",
        "limits.cpu": "12", "limits.memory": "24Gi", "pods": "8", "requests.storage": "12Gi", "persistentvolumeclaims": "1"}}),
        obj("PersistentVolumeClaim", "granite-model", {"accessModes": ["ReadWriteMany"], "storageClassName": storage_class,
            "resources": {"requests": {"storage": "12Gi"}}}), network, ingress, job, serving,
        obj("Service", "granite-provider", {"selector": {"role": "granite-provider"}, "ports": [{"name": "http", "port": 8080, "targetPort": 8080}]})]
    return {"apiVersion": "v1", "kind": "List", "items": items}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--storage-class", required=True)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    a.output.write_text(json.dumps(build("folsom-agent-testbed", a.storage_class), indent=2) + "\n")
