"""Operator for Basic demo. Keep the GitHub session and kubeconfig outside pods."""
import argparse
import base64
import json
from pathlib import Path
import re
import subprocess as sp
import tempfile
import time

REPO = "hieummt05/MLOps_Deployment"
K = ["kubectl","-n","mlops-sentiment"]
GH = ["gh","api","repos/"+REPO+"/"]
FILE = "contents/k8s/overlays/gcp-harbor/kustomization.yaml"
BASE = "10.43.0.99/mlops/model-service@sha256:624744608db6c01989e19a8efc7052cf6d230822dc605f31d2f85cf7d47863cc"
TAG = "# Basic demo release (managed by release.py)"
BLOCK = """
- target:
    kind: Deployment
    name: model-service
  patch: |-
    - op: replace
      path: /spec/template/spec/containers/0/image
      value: """ + BASE.split("@")[0] + "@"


def github(path,body=None):
    cmd = [*GH[:2],GH[2]+path]
    if body is not None:
        cmd += ["-X","PUT","--input","-"]
    return json.loads(sp.check_output(cmd,input=json.dumps(body).encode() if body else None))


def pod(code):
    return json.loads(sp.check_output(K+["exec","deploy/basic-training","--","python","-B","-c",
        "import json,pathlib; root=pathlib.Path('/private'); p=root/'pending.json'\n"+code]))


def pending():
    return pod("print(p.read_text() if p.exists() else 'null')")


def check_cluster():
    if set(sp.check_output(K+["get","nodes","-o","name"],text=True).split())!={
        "node/mlops-k3s-demo-server","node/mlops-k3s-demo-agent"}:
        raise RuntimeError("Not the approved GCP demo cluster")


def wait_for(callback,seconds=600,interval=6):
    until = time.monotonic()+seconds
    while time.monotonic()<until:
        result = callback()
        if result:
            return result
        time.sleep(interval)
    raise TimeoutError("Check controller, GitHub Actions and Argo CD; pending request retained")


def build(event):
    rid = event["id"]
    def lookup():
        runs = github("actions/workflows/basic_release.yml/runs?per_page=50")["workflow_runs"]
        return next((x for x in runs if x["display_title"]=="Basic release "+rid and x["head_branch"]=="main"),None)
    if not lookup():
        cmd = ["gh","workflow","run","basic_release.yml","-R",REPO,"--ref","main"]
        for key in ("id","version","artifact","sha256"):
            cmd.extend(["-f",("request_id" if key=="id" else key)+"="+event[key]])
        sp.run(cmd,check=True)
    run = wait_for(lookup,90)
    print(run["html_url"],flush=True)
    def complete():
        status = github("actions/runs/"+str(run["id"]))
        if status["status"]=="completed":
            if status["conclusion"]!="success":
                raise RuntimeError("Build failed. Inspect and rerun this workflow. Deployment unchanged.")
            return True
    wait_for(complete,1500,12)
    with tempfile.TemporaryDirectory() as tmp:
        sp.run(["gh","run","download",str(run["id"]),"-R",REPO,"-n","basic-digest","-D",tmp],check=True)
        receipt = json.loads((Path(tmp)/"basic-digest.json").read_text())
    if any(receipt[k]!=event[k] for k in ("id","version","sha256")):
        raise ValueError("Image receipt mismatch")
    return receipt["image"]


def patch(text,digest,previous):
    if not re.fullmatch("sha256:[0-9a-f]{64}",digest):
        raise ValueError("Invalid digest")
    base,marker,prior = text.partition(TAG)
    if not base.rstrip().endswith("value: "+BASE):
        raise ValueError("Unexpected base image")
    if marker and not re.fullmatch(re.escape(BLOCK)+r"sha256:[0-9a-f]{64}\n?",prior):
        raise ValueError("Unexpected Basic patch")
    new = base.rstrip()+"\n"
    if digest!=BASE.split("@")[1]:
        new += TAG+BLOCK+digest+"\n"
    if new!=text and (marker!="")!=(previous!="1"):
        raise ValueError("Unexpected transition")
    return new


def publish(event,digest):
    head = github("commits/deploy")["sha"]
    file = github(FILE+"?ref="+head)
    text = base64.b64decode(file["content"]).decode()
    updated = patch(text,digest,event["previous"])
    if pending()!=event:
        raise RuntimeError("Request changed")
    if updated!=text:
        response = github(FILE,dict(message="deploy: Basic v"+event["version"]+" "+event["id"]+" [skip ci]",
                              branch="deploy",sha=file["sha"],content=base64.b64encode(updated.encode()).decode()))
        head = response["commit"]["sha"]
        print("GitOps",head,flush=True)
    sp.run(["kubectl","-n","argocd","annotate","application","mlops-sentiment-gcp",
            "argocd.argoproj.io/refresh=normal","--overwrite"],check=True)
    return head

def verify(event,digest,head):
    def live():
        argo = json.loads(sp.check_output(["kubectl","-n","argocd","get","application",
                                            "mlops-sentiment-gcp","-o","json"]))["status"]
        if argo["sync"]["status"]!="Synced" or argo["health"]["status"]!="Healthy":
            return False
        if argo["sync"]["revision"]!=head:
            return False
        obj = json.loads(sp.check_output(K+["get","deployment","model-service","-o","json"]))
        if not obj["spec"]["template"]["spec"]["containers"][0]["image"].endswith("@"+digest):
            return False
        if obj["status"].get("updatedReplicas")!=obj["spec"]["replicas"]:
            return False
        return argo["sync"]["revision"]
    revision = wait_for(live)
    sp.run(K+["rollout","status","deployment/model-service","--timeout=90s"],check=True)
    result = pod("""import requests
r=requests.post("http://model-service:8000/predict",params={"review":"Great app","project_id":"default"},timeout=8)
r.raise_for_status()
print(json.dumps(r.json()))""")
    expected = "single-15k-v1" if event["version"]=="1" else "basic-demo-v"+event["version"]
    if (result["tier"]!="basic" or result["model_version"]!=expected or len(result["emotion_labels"])!=1
        or (event["version"]!="1" and result["weights_sha256"]!=event["sha256"])):
        raise ValueError("Live prediction did not match the requested release")
    print("Verified /predict",expected,result["emotion_labels"],revision,flush=True)
    return revision


def finish(event,digest,revision):
    record = dict(event,status="success",image=digest,revision=revision)
    return pod("""import sys
sys.path.insert(0,"/code")
import trainer as t
record=json.loads(%r)
current=t.read(p)
if current["id"]!=record["id"]: raise ValueError("Stale request")
t.ml("registered-models/alias",name=t.NAME,alias="champion",version=current["version"])
t.save(root/("event-"+current["id"]+".json"),record)
p.unlink()
print(json.dumps(record))""" % json.dumps(record))


def process(event):
    if not re.fullmatch("[0-9a-f]{32}",event["id"]):
        raise ValueError("Unknown request")
    print("Approved request",event["previous"],"->",event["version"],event["id"],flush=True)
    digest = BASE.split("@")[1] if event["version"]=="1" else build(event)
    head = publish(event,digest)
    revision = verify(event,digest,head)
    finish(event,digest,revision)
    print("Release verified",digest,flush=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute",action="store_true")
    parser.add_argument("--count",type=int,choices=[1,2],default=1)
    args = parser.parse_args()
    check_cluster()
    if not args.execute:
        print(pending() or "No pending release. --execute waits for UI approval.")
    else:
        for _ in range(args.count):
            print("Waiting for the next approved Basic release...",flush=True)
            process(wait_for(pending,1800,6))
