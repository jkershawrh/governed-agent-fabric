"""In-namespace transport and artifact checks; not a MaaS certification."""
import json
from pathlib import Path
from model_manifest import IMAGE, MODEL_REVISION

CLIENT = '''import json,os,pathlib,time,urllib.request,urllib.error
base="http://granite-provider:8080"
def call(path,key=None,body=None):
 headers={"Content-Type":"application/json"}
 if key: headers["Authorization"]="Bearer "+key
 data=None if body is None else json.dumps(body).encode()
 try:
  with urllib.request.urlopen(urllib.request.Request(base+path,data=data,headers=headers),timeout=60) as r:return r.status,json.loads(r.read())
 except urllib.error.HTTPError as e:return e.code,{}
for attempt in range(90):
 try:
  code,models=call("/v1/models",os.environ["MODEL_API_KEY"])
  if code==200:break
 except Exception: pass
 time.sleep(10)
else:raise RuntimeError("provider did not become available")
missing,_=call("/v1/models")
wrong,_=call("/v1/models","deliberately-invalid-test-key")
code,response=call("/v1/chat/completions",os.environ["MODEL_API_KEY"],{"model":"granite-2b-cpu","messages":[{"role":"user","content":"In this synthetic test, reply with the word READY."}],"temperature":0,"max_tokens":16})
manifest=json.loads(pathlib.Path("/models/granite/artifact-manifest.json").read_text())
checks={"correct_key_allowed":True,"missing_key_denied":missing in (401,403),"wrong_key_denied":wrong in (401,403),"model_name_observed":any(x.get("id")=="granite-2b-cpu" for x in models.get("data",[])),"completion_returned":code==200 and bool(response.get("choices")),"revision_matched":manifest["revision"]=="de37a2ed8ca9d5998813abd8e379b6a5d1aee87c"}
choices=response.get("choices") or [{}]
report={"schema_version":"folsom.provider-baseline/v1","checks":checks,"artifact_sha256":manifest["artifact_sha256"],"model_manifest":manifest,"response_model":response.get("model"),"synthetic_response":choices[0].get("message",{}).get("content"),"usage":response.get("usage"),"scope":"private-provider-baseline","maas_qualified":False}
print("QUALIFICATION_REPORT "+json.dumps(report,sort_keys=True))
raise SystemExit(0 if all(checks.values()) else 1)
'''


def build():
    ns = "folsom-agent-testbed"
    return {"apiVersion": "v1", "kind": "List", "items": [
        {"apiVersion": "networking.k8s.io/v1", "kind": "NetworkPolicy", "metadata": {"name": "qualification-egress", "namespace": ns},
         "spec": {"podSelector": {"matchLabels": {"role": "qualification-client"}}, "policyTypes": ["Egress"],
                  "egress": [{"to": [{"podSelector": {"matchLabels": {"role": "granite-provider"}}}], "ports": [{"protocol": "TCP", "port": 8080}]},
                             {"ports": [{"protocol": "UDP", "port": 53}, {"protocol": "TCP", "port": 53},
                                        {"protocol": "UDP", "port": 5353}, {"protocol": "TCP", "port": 5353}]}]}},
        {"apiVersion": "batch/v1", "kind": "Job", "metadata": {"name": "provider-qualification", "namespace": ns,
            "labels": {"app.kubernetes.io/part-of": "folsom-agent-testbed"}},
         "spec": {"backoffLimit": 0, "activeDeadlineSeconds": 1200, "template": {
             "metadata": {"labels": {"role": "qualification-client"}}, "spec": {
                 "serviceAccountName": "testbed-reader", "automountServiceAccountToken": False, "restartPolicy": "Never",
                 "containers": [{"name": "qualification", "image": IMAGE, "command": ["python", "-c", CLIENT],
                     "env": [{"name": "MODEL_API_KEY", "valueFrom": {"secretKeyRef": {"name": "model-api-key", "key": "key"}}}],
                     "resources": {"requests": {"cpu": "100m", "memory": "128Mi"}, "limits": {"cpu": "500m", "memory": "256Mi"}},
                     "securityContext": {"allowPrivilegeEscalation": False, "capabilities": {"drop": ["ALL"]}},
                     "volumeMounts": [{"name": "models", "mountPath": "/models", "readOnly": True}]}],
                 "volumes": [{"name": "models", "persistentVolumeClaim": {"claimName": "granite-model"}}]}}}}
    ]}


if __name__ == "__main__":
    Path("deploy/provider-qualification.json").write_text(json.dumps(build(), indent=2) + "\n")
