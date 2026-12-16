"""Exercise the private release queue and stop at the first unexpected state.
Only use during an exclusive demo window. Assumes all three tiers are live at V1.
"""
import json, os, re, subprocess as sp, sys, time
K=["kubectl","--kubeconfig",os.environ["KUBECONFIG"]]
GH=["gh","-R","hieummt05/MLOps_Deployment"]
def output(cmd):
    return sp.check_output(cmd,text=True,timeout=50).strip()
if set(output(K+["get","nodes","-o","name"]).split())!={"node/mlops-k3s-demo-server","node/mlops-k3s-demo-agent"}:
    raise SystemExit("Not the demo cluster")

def control(action,**data):
    code="import requests,os; r=requests.post('http://basic-training:8001/control/"+action+"',json="+repr(data)+",headers={'X-Key':os.environ['LIFECYCLE_TOKEN']},timeout=35); r.raise_for_status();print(r.text)"
    return json.loads(output(K+["-n","mlops-sentiment","exec","deploy/backend","--","python","-c",code]))
def argo():
    return json.loads(output(K+["-n","argocd","get","app","mlops-sentiment-gcp","-o","json"]))["status"]
def ready():
    status=argo()
    return status["sync"]["status"]=="Synced" and status["health"]["status"]=="Healthy" and status["sync"]["revision"]==output(["git","ls-remote","--heads","origin","deploy"]).split()[0]
def live():
    models=control("models")
    return {m["name"]:m["version"] for m in models if m["current_stage"]=="Production"}
def change(tier,num):
    for _ in range(8):
        if ready(): break
        time.sleep(5)
    else: raise SystemExit("Cluster or GitOps is not ready")
    name="Emotion-50K-"+tier
    before=live()
    event=control("release",model_name=name,version=num,user="demo-verification")
    print(event["id"],tier,num,flush=True)
    sp.run(GH+["workflow","run","basic_release.yml","--ref","main"],check=True)
    refreshed=set()
    last=None
    for _ in range(85):
        time.sleep(7)
        current=next(e for e in control("history") if e["id"]==event["id"])
        status=current["status"]
        if last!=status:
            print(status,current.get("workflow"),current.get("revision"),flush=True)
            last=status
        if status in ("failed","halted","cancelled"): raise SystemExit(status)
        if status=="success":
            for _ in range(8):
                if live()=={**before,name:num} and ready(): return
                time.sleep(5)
            raise SystemExit("Unexpected live state")
        rev=current.get("revision")
        if rev and rev not in refreshed:
            sp.run(K+["-n","argocd","annotate","app","mlops-sentiment-gcp","argocd.argoproj.io/refresh=normal","--overwrite"],check=True)
            refreshed.add(rev)
    raise SystemExit("Check pending event before continuing")

for tier in sys.argv[1:]:
    if tier.startswith("restore-"):
        tier=tier.removeprefix("restore-")
        if tier not in ("basic","pro","vip") or live()["Emotion-50K-"+tier]=="1": raise SystemExit("No rollback needed")
        change(tier,"1")
        continue
    if tier not in ("basic","pro","vip"): raise SystemExit("Unknown tier")
    if len(live())!=3 or set(live().values())!={"1"}: raise SystemExit("Expected V1")
    number=max(int(v["version"]) for v in control("models") if v["name"]=="Emotion-50K-"+tier and v["current_stage"]=="Candidate")
    change(tier,str(number))
    change(tier,"1")
