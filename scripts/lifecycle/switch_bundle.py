"""Switch the complete demo bundle via GitOps. Read-only unless --execute."""
import argparse
import base64
import json
import subprocess as sp
from release import BASE, FILE, K, TAG, check_cluster, github, pending, wait_for

IMAGE = {"15k":BASE, "50k":BASE.split("@")[0]+"@sha256:12001bc9bddb0dc345ea5ac9cac3192cd6c8a6ca746c9f90e33433d26ea3541a"}
SECRET = {size:"bulk-router-single-"+size+"-v1" for size in IMAGE}
APP = ["kubectl","-n","argocd","get","application","mlops-sentiment-gcp","-o","json"]


def plan(text,size):
    if TAG in text:
        raise ValueError("Rollback the Basic candidate to 15K v1 first")
    current = [v for v in IMAGE if text.count("value: "+IMAGE[v])==1
               and text.count("secretName: "+SECRET[v])==1]
    if len(current)!=1 or not text.rstrip().endswith("value: "+IMAGE[current[0]]):
        raise ValueError("Unexpected release state, check GitOps")
    old=current[0]
    return text.replace("value: "+IMAGE[old],"value: "+IMAGE[size]).replace(
        "secretName: "+SECRET[old],"secretName: "+SECRET[size])


def healthy():
    s=json.loads(sp.check_output(APP))["status"]
    if s["sync"]["status"]=="Synced" and s["health"]["status"]=="Healthy":
        return s["sync"]["revision"]


def verify(size):
    for name in ("model-service","model-pro","model-vip","model-router"):
        sp.run(K+["rollout","status","deployment/"+name,"--timeout=150s"],check=True)
        obj=json.loads(sp.check_output(K+["get","deploy",name,"-o","json"]))
        spec=obj["spec"]["template"]["spec"]
        if name=="model-router":
            if not any(v.get("secret",{}).get("secretName")==SECRET[size] for v in spec["volumes"]):
                raise ValueError("Router secret mismatch")
        elif spec["containers"][0]["image"]!=IMAGE[size]:
            raise ValueError("Tier image mismatch")
    # The isolated trainer can reach Basic only. Probe from the real API caller.
    code="""import requests,json
out={}
for name in ["model-service","model-pro-service","model-vip-service","model-router-service"]:
    res=requests.get("http://"+name+":8000/readyz",timeout=10)
    res.raise_for_status()
    item=res.json()
    out[name]=item.get("model_version",item.get("version"))
print(json.dumps(out))"""
    data=json.loads(sp.check_output(K+["exec","deploy/backend","--","python","-B","-c",code]))
    print(data)
    for name,v in data.items():
        if v!=("bulk-" if name=="model-router-service" else "")+"single-"+size+"-v1":
            raise ValueError("Live version mismatch")


def switch(size,execute):
    check_cluster()
    if pending():
        raise RuntimeError("Pending Basic rollout")
    head=github("commits/deploy")["sha"]
    if healthy()!=head:
        raise RuntimeError("Wait for Argo CD to sync deploy and become Healthy")
    obj=github(FILE+"?ref="+head)
    text=base64.b64decode(obj["content"]).decode()
    new=plan(text,size)
    print("Target",size,IMAGE[size],SECRET[size],"change:",new!=text,flush=True)
    if new!=text:
        if not execute:
            print("Preview only. Add --execute to apply.")
            return
        sp.run(K+["get","secret",SECRET[size],"-o","name"],check=True)
        if pending() or github("commits/deploy")["sha"]!=head:
            raise RuntimeError("Conflict, preview again")
        updated=github(FILE,dict(message="deploy: switch demo bundle to "+size+" [skip ci]",
            branch="deploy",sha=obj["sha"],content=base64.b64encode(new.encode()).decode()))
        head=updated["commit"]["sha"]
        print("GitOps",head,flush=True)
        sp.run(["kubectl","-n","argocd","annotate","application","mlops-sentiment-gcp",
                "argocd.argoproj.io/refresh=normal","--overwrite"],check=True)
        wait_for(lambda:healthy()==head,seconds=600)
    verify(size)
    print("Verified",size,head)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("size",choices=list(IMAGE))
    parser.add_argument("--execute",action="store_true")
    a=parser.parse_args()
    switch(a.size,a.execute)
