"""Private CPU retraining for an immutable demo batch, with validation-only gating."""
from pathlib import Path
from threading import Lock
from time import time
from uuid import uuid4
import hashlib
import json
import os
import re
import secrets

from fastapi import FastAPI, Header, HTTPException
import joblib
import numpy as np
import requests
from scipy import sparse
from sklearn.metrics import accuracy_score, f1_score
from sklearn.linear_model import LogisticRegression
from sklearn.feature_extraction.text import TfidfTransformer
from sklearn.pipeline import make_pipeline

api = FastAPI(docs_url=None,redoc_url=None)
ROOT = Path("/private/50k-v1")
BUNDLE = ROOT/"features.npz"
PIN = "c1c24705498ba98cd36de7b2587bb455b8ff6454824f0652c2ed3d655c7f3ed4"
NAME = "Emotion-50K-basic"
BASE = "single-50k-v1"
ML = "http://mlflow:5000"
AF = "http://airflow-demo:8080"
DAG = "/api/v2/dags/retrain_basic/dagRuns"
LOCK = Lock()
MARGIN = 0.01  # absolute non-inferiority margin for this technical demo only


def save(path,obj):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(obj,allow_nan=False))
    temp.replace(path)


def read(path):
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(token,key):
    if not token or not secrets.compare_digest(token,os.environ[key]):
        raise HTTPException(403,"Unauthorized")


def call(method,url,**kwargs):
    r = requests.request(method,url,timeout=20,allow_redirects=False,**kwargs)
    if not 200<=r.status_code<300:
        raise HTTPException(502,f"Upstream {url.split('?')[0]} returned {r.status_code}")
    return r.json() if r.content else {}


def ml(path,**payload):
    return call("POST",ML+"/api/2.0/mlflow/"+path,json=payload)


def airflow(method,body=None):
    auth = call("POST",AF+"/auth/token",json={"username":"lifecycle","password":os.environ["OPERATOR"]})
    return call(method,AF+DAG+("?limit=25&order_by=-run_after" if method=="GET" else ""),
                headers={"Authorization":"Bearer "+auth["access_token"]},json=body)


def matrix(part,n):
    if sha(BUNDLE)!=PIN:
        raise ValueError("Untrusted dataset")
    with np.load(BUNDLE,allow_pickle=False) as z:
        data,indices,ptr,y = [z[part+"_"+k] for k in ("data","indices","indptr","y")]
    x = sparse.csr_matrix((data,indices,ptr),shape=(n,131072))
    x.check_format(full_check=True)
    if len(y)!=n or y.min()<0 or y.max()>7 or not np.isfinite(data).all():
        raise ValueError("Invalid matrix")
    return x,y


def examples():
    # 10 templates x 10 distinct app surfaces. Labels fixed, never inferred.
    templates = [
        ("I love the new {}",0),("I am so happy with the {}",0),
        ("I feel sad that they removed the {}",1),("I'm scared to use the {}",2),
        ("I am furious about the broken {}",3),("I hate how the {} keeps crashing",3),
        ("The spam on the {} is disgusting",4),("Wow, I never expected the {} to work offline",5),
        ("The {} is a pathetic joke",6),("The {} is in the settings menu",7)]
    areas = ["video player","search tab","widget","inbox","account page","download button",
             "help page","music library","review screen","new dashboard"]
    return zip(*[(text.format(area),label) for text,label in templates for area in areas])


def model():
    file = Path("/app/artifacts/basic/basic.joblib")
    if sha(file)!="113b5fe4a92a24caaf5f4e4acdeadb747110d4582eafa0941534d1153238d793":
        raise ValueError("Not the registered Basic 50K v1")
    return joblib.load(file)


def score(clf):
    x,y = matrix("val",407)
    pred = clf.predict(x)
    return dict(accuracy=float(accuracy_score(y,pred)),
                macro_f1=float(f1_score(y,pred,average="macro",labels=list(range(8)),zero_division=0)))


def passes(metrics,base):
    return all(np.isfinite(metrics[k]) and metrics[k]>=base[k]-MARGIN for k in ("accuracy","macro_f1"))


def fit(folder):
    x,y = matrix("train",50000)
    features = model()[0]
    texts,labels = examples()
    x = sparse.vstack([x,features.transform(list(texts))],format="csr")
    y = np.concatenate([y,labels])
    counts = np.bincount(y)
    weights = (counts.max()/counts)**0.35
    clf = make_pipeline(TfidfTransformer(sublinear_tf=True),
                        LogisticRegression(C=5,solver="lbfgs",max_iter=800,tol=.00003))
    clf.fit(x,y,logisticregression__sample_weight=weights[y])
    if not np.array_equal(clf.classes_,np.arange(8)) or clf[-1].n_iter_.max()>=800:
        raise ValueError("Class or convergence check failed")
    np.savez_compressed(folder/"weights.npz",idf=clf[0].idf_,coef=clf[1].coef_,bias=clf[1].intercept_)
    return {"rows":len(y),"sha256":sha(folder/"weights.npz")}


def evaluate(folder):
    x,y = matrix("val",407)
    tf = TfidfTransformer(sublinear_tf=True)
    with np.load(folder/"weights.npz",allow_pickle=False) as a:
        tf.idf_ = a["idf"]
        logits = tf.transform(x) @ a["coef"].T + a["bias"]
    if logits.shape!=(407,8) or not np.isfinite(logits).all():
        raise ValueError("Invalid output")
    pred = logits.argmax(1)
    # Keep the deployed validation threshold fixed; remeasure early exits on each fit.
    probs = np.exp(logits-logits.max(axis=1,keepdims=True))
    probs /= probs.sum(axis=1,keepdims=True)
    early = probs.max(1)>=0.95
    baseline = model()[1]
    first = baseline.predict_proba(x)
    ref_early = first.max(1)>=0.95
    metrics = dict(accuracy=float(accuracy_score(y,pred)),
                   macro_f1=float(f1_score(y,pred,average="macro",labels=list(range(8)),zero_division=0)))
    base = score(baseline)
    metrics.update(threshold=0.95,early_count=int(early.sum()),
                   early_wrong=int((early & (pred!=y)).sum()),
                   reference_early_count=int(ref_early.sum()),
                   reference_early_wrong=int((ref_early & (first.argmax(1)!=y)).sum()))
    return dict(metrics=metrics,reference=base,passed=bool(passes(metrics,base)),margin=MARGIN,
                val_rows=407,sha256=sha(folder/"weights.npz"))


def versions():
    return call("GET",ML+"/api/2.0/mlflow/model-versions/search",
                params={"filter":f"name='{NAME}'"}) .get("model_versions",[])


def register(folder,gate):
    if folder.name=="baseline" or not (ROOT/"v1.json").exists():
        raise ValueError("Use the existing registered 50K baseline")
    experiment = "K3s-single-emotion-50k-v1"
    found = ml("experiments/search",filter=f"name = '{experiment}'",max_results=10).get("experiments",[])
    eid = found[0]["experiment_id"] if found else ml("experiments/create",name=experiment)["experiment_id"]
    path = folder/"run.json"
    if not path.exists():
        info = ml("runs/create",experiment_id=eid,start_time=int(time()*1000),run_name=folder.name)["run"]["info"]
        save(path,info)
    info = read(path)
    rid = info["run_id"]
    now = int(time()*1000)
    uri = info["artifact_uri"].rstrip("/")
    if not uri.startswith("mlflow-artifacts:/"):
        raise ValueError("Expected proxied artifacts")
    key = uri.split(":",1)[1].strip("/")+"/weights.npz"
    if not re.fullmatch(r"[0-9]+/[a-f0-9]{32}/artifacts/weights.npz",key):
        raise ValueError("Invalid artifact key")
    url = ML+"/api/2.0/mlflow-artifacts/artifacts/"+key
    data = (folder/"weights.npz").read_bytes()
    if hashlib.sha256(data).hexdigest()!=gate["sha256"]:
        raise ValueError("Changed weights")
    call("PUT",url,data=data,headers={"Content-Type":"application/octet-stream"})
    if requests.get(url,timeout=20).content!=data:
        raise ValueError("MLflow artifact mismatch")
    params = dict(dataset_sha=PIN,rows=50100,synthetic_rows=100,validation_rows=407,
                  base_version=BASE,
                  gate="pass" if gate["passed"] else "blocked",weights=gate["sha256"],margin=MARGIN)
    ml("runs/log-batch",run_id=rid,
       params=[dict(key=k,value=str(v)) for k,v in params.items()],
       metrics=[dict(key=k,value=v,step=0,timestamp=now) for k,v in gate["metrics"].items()])
    ml("runs/update",run_id=rid,end_time=now,status="FINISHED")
    existing = versions()
    if not existing:
        registered = call("GET",ML+"/api/2.0/mlflow/registered-models/search").get("registered_models",[])
        if not any(r["name"]==NAME for r in registered):
            ml("registered-models/create",name=NAME)
    version = next((v for v in existing if v["run_id"]==rid),None)
    if not version:
        version = ml("model-versions/create",name=NAME,source=uri+"/weights.npz",run_id=rid,
                     tags=[dict(key=k,value=str(v)) for k,v in params.items()])["model_version"]
    num = str(version["version"])
    if int(num)<2:
        raise ValueError("Expected a new candidate")
    item = dict(name=NAME,version=num,run_id=rid,artifact=key,metrics=gate["metrics"],
                gate=gate["passed"],sha256=gate["sha256"],run=folder.name,
                label="single-50k-v"+num)
    save(ROOT/("v"+num+".json"),item)
    return item


def bootstrap():
    # Attach the existing version, never create a second v1 or reset a live candidate.
    v = next((r for r in versions() if r["version"]=="1"),None)
    rid="c9ab62f8c87d42eabfbb8811a6cf185e"
    if (not v or v["status"]!="READY" or v["run_id"]!=rid
            or v["source"]!=f"mlflow-artifacts:/3/{rid}/artifacts/basic"):
        raise ValueError("Unexpected 50K baseline")
    if (ROOT/"v1.json").exists():
        return read(ROOT/"v1.json")
    if call("GET","http://model-service:8000/metadata")["model_version"]!=BASE:
        raise ValueError("Refuse to overwrite a live candidate")
    matrix("train",50000)
    metrics=score(model()[1])
    if not np.allclose([metrics["accuracy"],metrics["macro_f1"]],[313/407,0.3993730755644132]):
        raise ValueError("Validation mismatch")
    item=dict(name=NAME,version="1",run_id=rid,artifact=f"3/{rid}/artifacts/basic/basic.joblib",
              metrics=metrics,gate=True,sha256=sha(Path("/app/artifacts/basic/basic.joblib")),
              run="baseline",label=BASE)
    ml("registered-models/alias",name=NAME,alias="champion",version="1")
    save(ROOT/"v1.json",item)
    return item


@api.get("/ready")
def ready():
    return {"ready":True,"data":BUNDLE.is_file()}


@api.post("/task/{step}")
def task(step:str,body:dict,x_dag:str=Header()):
    require(x_dag,"DAG_TOKEN")
    run = body["run"]
    if not re.fullmatch("demo_[0-9a-f]{32}",run):
        raise HTTPException(400,"Use Training Management")
    folder = ROOT/run
    if not (folder/"request.json").is_file():
        raise HTTPException(403,"Unknown request")
    if step=="validate":
        matrix("train",50000)
        matrix("val",407)
        return dict(training=50000,validation=407,extra=100)
    if step=="train":
        return fit(folder)
    if step=="gate":
        result = evaluate(folder)
        save(folder/"gate.json",result)
        return result
    if step=="register":
        return register(folder,read(folder/"gate.json"))
    raise HTTPException(404)


def registry():
    found = {str(v["version"]):v for v in versions()}
    live = call("GET","http://model-service:8000/metadata")["model_version"]
    items = []
    for path in ROOT.glob("v[0-9]*.json"):
        v = read(path)
        remote = found.get(v["version"])
        if not remote or remote["run_id"]!=v["run_id"] or remote.get("status")!="READY":
            continue
        stage = ("Production" if live==v["label"] else "Blocked" if not v["gate"]
                 else "Rollback" if v["version"]=="1" else "Candidate")
        items.append({**v,"current_stage":stage,"tier_label":"BASIC"})
    return sorted(items,key=lambda v:int(v["version"]),reverse=True)


def release(version,user):
    items = registry()
    current = next((v for v in items if v["current_stage"]=="Production"),None)
    target = next((v for v in items if v["version"]==version),None)
    if not current or not target or not target["gate"] or target==current:
        raise HTTPException(409,"Invalid or blocked transition")
    if current["version"]!="1" and version!="1":
        raise HTTPException(409,"Rollback to V1 first")
    if version!="1":
        gate = evaluate(ROOT/target["run"])
        if not gate["passed"] or gate["sha256"]!=target["sha256"]:
            raise HTTPException(409,"Gate verification failed")
    if (ROOT/"pending.json").exists():
        raise HTTPException(409,"Another rollout is pending")
    event = dict(id=uuid4().hex,time=int(time()*1000),user=user,previous=current["version"],
                 version=version,sha256=target["sha256"],artifact=target["artifact"],status="queued")
    save(ROOT/"pending.json",event)
    return event


@api.post("/control/{action}")
def control(action:str,body:dict,x_key:str=Header()):
    require(x_key,"LIFECYCLE_TOKEN")
    if action=="models":
        return registry()
    if action=="history":
        return sorted([read(f) for f in ROOT.glob("event-*.json")]+
                      ([read(ROOT/"pending.json")] if (ROOT/"pending.json").exists() else []),
                      key=lambda r:r["time"],reverse=True)[:25]
    if action=="runs":
        return [r for r in airflow("GET")["dag_runs"]
                if (r.get("conf") or {}).get("data_source")=="validated_50k_plus_100"]
    with LOCK:
        if action=="train":
            if body.get("data_source")!="validated_50k_plus_100" or body.get("tier")!="basic":
                raise HTTPException(409,"Only the approved 50K batch is supported")
            if not (ROOT/"v1.json").exists():
                raise HTTPException(409,"Baseline unavailable")
            if any(r["state"] in ("queued","running") for r in airflow("GET")["dag_runs"]):
                raise HTTPException(409,"Another DAG is running")
            run = "demo_"+uuid4().hex
            (ROOT/run).mkdir()
            save(ROOT/run/"request.json",body)
            return airflow("POST",dict(dag_run_id=run,logical_date=None,conf=body))
        if action=="release":
            if body.get("model_name")!=NAME:
                raise HTTPException(409,"Unexpected release family")
            return release(body["version"],body["user"])
    raise HTTPException(404)
