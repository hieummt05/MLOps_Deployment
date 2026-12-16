"""Private CPU retraining for an immutable demo batch, with validation-only gating."""

from pathlib import Path
from threading import Lock
from time import time
from uuid import uuid4
import asyncio
from contextlib import asynccontextmanager, suppress
import hashlib
import json
import os
import re
import secrets

from fastapi import FastAPI, Header, HTTPException
import upload_batch
import joblib
import numpy as np
import requests
from scipy import sparse
from sklearn.metrics import accuracy_score, f1_score
from sklearn.linear_model import LogisticRegression
from sklearn.feature_extraction.text import TfidfTransformer
from sklearn.pipeline import make_pipeline

async def cleanup_previews():
    while True:
        if upload_batch.LOCK.acquire(blocking=False):
            try:
                upload_batch.purge(ROOT / "previews")
            finally:
                upload_batch.LOCK.release()
        await asyncio.sleep(300)


@asynccontextmanager
async def lifespan(app):
    job = asyncio.create_task(cleanup_previews())
    try:
        yield
    finally:
        job.cancel()
        with suppress(asyncio.CancelledError):
            await job


api = FastAPI(docs_url=None, redoc_url=None, lifespan=lifespan)
ROOT = Path("/private/50k-v1")
BUNDLE = ROOT / "features.npz"
PIN = "c1c24705498ba98cd36de7b2587bb455b8ff6454824f0652c2ed3d655c7f3ed4"
FAMILY = "Emotion-50K-"
BASE = "single-50k-v1"
ML = "http://mlflow:5000"
AF = "http://airflow-demo:8080"
DAG = "/api/v2/dags/retrain_basic/dagRuns"
LOCK = Lock()
MARGIN = 0.01  # absolute non-inferiority margin for this technical demo only


def save(path, obj):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(obj, allow_nan=False))
    temp.replace(path)


def read(path):
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(token, key):
    if not token or not secrets.compare_digest(token, os.environ[key]):
        raise HTTPException(403, "Unauthorized")


def call(method, url, **kwargs):
    r = requests.request(method, url, timeout=20, allow_redirects=False, **kwargs)
    if not 200 <= r.status_code < 300:
        raise HTTPException(
            502, f"Upstream {url.split('?')[0]} returned {r.status_code}"
        )
    return r.json() if r.content else {}


def ml(path, **payload):
    return call("POST", ML + "/api/2.0/mlflow/" + path, json=payload)


def airflow(method, body=None):
    auth = call(
        "POST",
        AF + "/auth/token",
        json={"username": "lifecycle", "password": os.environ["OPERATOR"]},
    )
    return call(
        method,
        AF + DAG + ("?limit=25&order_by=-run_after" if method == "GET" else ""),
        headers={"Authorization": "Bearer " + auth["access_token"]},
        json=body,
    )


def matrix(part, n):
    if sha(BUNDLE) != PIN:
        raise ValueError("Untrusted dataset")
    with np.load(BUNDLE, allow_pickle=False) as z:
        data, indices, ptr, y = [
            z[part + "_" + k] for k in ("data", "indices", "indptr", "y")
        ]
    x = sparse.csr_matrix((data, indices, ptr), shape=(n, 131072))
    x.check_format(full_check=True)
    if len(y) != n or y.min() < 0 or y.max() > 7 or not np.isfinite(data).all():
        raise ValueError("Invalid matrix")
    return x, y


def examples():
    # 10 templates x 10 distinct app surfaces. Labels fixed, never inferred.
    templates = [
        ("I love the new {}", 0),
        ("I am so happy with the {}", 0),
        ("I feel sad that they removed the {}", 1),
        ("I'm scared to use the {}", 2),
        ("I am furious about the broken {}", 3),
        ("I hate how the {} keeps crashing", 3),
        ("The spam on the {} is disgusting", 4),
        ("Wow, I never expected the {} to work offline", 5),
        ("The {} is a pathetic joke", 6),
        ("The {} is in the settings menu", 7),
    ]
    areas = [
        "video player",
        "search tab",
        "widget",
        "inbox",
        "account page",
        "download button",
        "help page",
        "music library",
        "review screen",
        "new dashboard",
    ]
    return zip(
        *[(text.format(area), label) for text, label in templates for area in areas]
    )


def model():
    file = Path("/app/artifacts/basic/basic.joblib")
    if sha(file) != "113b5fe4a92a24caaf5f4e4acdeadb747110d4582eafa0941534d1153238d793":
        raise ValueError("Not the registered Basic 50K v1")
    return joblib.load(file)


def score(clf):
    x, y = matrix("val", 407)
    pred = clf.predict(x)
    return dict(
        accuracy=float(accuracy_score(y, pred)),
        macro_f1=float(
            f1_score(y, pred, average="macro", labels=list(range(8)), zero_division=0)
        ),
    )


def passes(metrics, base):
    return all(
        np.isfinite(metrics[k]) and metrics[k] >= base[k] - MARGIN
        for k in ("accuracy", "macro_f1")
    )


def fit(folder):
    x, y = matrix("train", 50000)
    extra = upload_batch.extra("basic", folder)
    if extra is None:
        texts, labels = examples()
        features = model()[0].transform(list(texts))
    else:
        features, labels = extra
    x = sparse.vstack([x, features], format="csr")
    y = np.concatenate([y, labels])
    counts = np.bincount(y)
    weights = (counts.max() / counts) ** 0.35
    clf = make_pipeline(
        TfidfTransformer(sublinear_tf=True),
        LogisticRegression(C=5, solver="lbfgs", max_iter=800, tol=0.00003),
    )
    clf.fit(x, y, logisticregression__sample_weight=weights[y])
    if not np.array_equal(clf.classes_, np.arange(8)) or clf[-1].n_iter_.max() >= 800:
        raise ValueError("Class or convergence check failed")
    np.savez_compressed(
        folder / "weights.npz",
        idf=clf[0].idf_,
        coef=clf[1].coef_,
        bias=clf[1].intercept_,
    )
    return {"rows": len(y), "sha256": sha(folder / "weights.npz")}


def evaluate_basic(folder):
    x, y = matrix("val", 407)
    tf = TfidfTransformer(sublinear_tf=True)
    with np.load(folder / "weights.npz", allow_pickle=False) as a:
        tf.idf_ = a["idf"]
        logits = tf.transform(x) @ a["coef"].T + a["bias"]
    if logits.shape != (407, 8) or not np.isfinite(logits).all():
        raise ValueError("Invalid output")
    pred = logits.argmax(1)
    # Keep the deployed validation threshold fixed; remeasure early exits on each fit.
    probs = np.exp(logits - logits.max(axis=1, keepdims=True))
    probs /= probs.sum(axis=1, keepdims=True)
    early = probs.max(1) >= 0.95
    baseline = model()[1]
    first = baseline.predict_proba(x)
    ref_early = first.max(1) >= 0.95
    metrics = dict(
        accuracy=float(accuracy_score(y, pred)),
        macro_f1=float(
            f1_score(y, pred, average="macro", labels=list(range(8)), zero_division=0)
        ),
    )
    base = score(baseline)
    metrics.update(
        threshold=0.95,
        early_count=int(early.sum()),
        early_wrong=int((early & (pred != y)).sum()),
        reference_early_count=int(ref_early.sum()),
        reference_early_wrong=int((ref_early & (first.argmax(1) != y)).sum()),
    )
    return dict(
        metrics=metrics,
        reference=base,
        passed=bool(passes(metrics, base)),
        margin=MARGIN,
        val_rows=407,
        sha256=sha(folder / "weights.npz"),
    )


SPECS = {
    "basic": (
        "model-service",
        PIN,
        "c9ab62f8c87d42eabfbb8811a6cf185e",
        "basic.joblib",
        "113b5fe4a92a24caaf5f4e4acdeadb747110d4582eafa0941534d1153238d793",
    ),
    "pro": (
        "model-pro-service",
        "a58f918241a26c26dddd7e9ef90189653f4d98d1df541f8e113323babfe7ae28",
        "c66c015ade06449db820e95a43904094",
        "pro.pt",
        "dc18645886970b441b6eceeaa315ff904f88045b16abd112ad9744ad4722ed28",
    ),
    "vip": (
        "model-vip-service",
        "8c70705b87ea32000e69ae571fff9663c85a92f1c8e5fb6464bd35c1d7985f19",
        "917ca060c83b4d418411b24742c73354",
        "model.safetensors",
        "3abf445046064bdfc87888304a3aa9d7fc8e93b04c1c0125e52148aba162c515",
    ),
}
V1 = "sha256:12001bc9bddb0dc345ea5ac9cac3192cd6c8a6ca746c9f90e33433d26ea3541a"
DATA_SHA = "f31ae2ced547d0ff84107c789c789605723d8fa15626be70d48af993feaf2cb9"
PENDING = ROOT / "pending.json"


def directory(t):
    if t not in SPECS:
        raise HTTPException(400, "Invalid tier")
    return ROOT if t == "basic" else ROOT / t


def vectors(t):
    path = ROOT / (t + ".npz")
    if sha(path) != SPECS[t][1]:
        raise ValueError("Unverified bundle")
    with np.load(path, allow_pickle=False) as z:
        x, y, w, b = z["x"], z["y"], z["coef"], z["bias"]
        d = {"pro": 64, "vip": 768}[t]
        if (
            str(z["source"]) != DATA_SHA
            or str(z["base"]) != SPECS[t][-1]
            or x.shape != (50507, d)
            or w.shape != (8, d)
            or b.shape != (8,)
            or y.shape != (50507,)
            or set(y[:50100]) != set(range(8))
            or not np.isfinite(x).all()
            or not np.array_equal(y[50100:], matrix("val", 407)[1])
        ):
            raise ValueError("Invalid feature contract")
    return x, y, w, b


def fit_head(t, folder):
    x, y, w, b = vectors(t)
    # Deterministic full-batch cross-entropy; no validation vectors in the gradient.
    extra = upload_batch.extra(t, folder)
    if extra is None:
        x, y = x[:50100], y[:50100]
    else:
        x = np.concatenate([x[:50000], extra[0]])
        y = np.concatenate([y[:50000], extra[1]])
    truth = np.eye(8, dtype=x.dtype)[y]
    for _ in range(5):
        logits = x @ w.T + b
        p = np.exp(logits - logits.max(1, keepdims=True))
        grad = p / p.sum(1, keepdims=True) - truth
        w -= 0.001 * (grad.T @ x) / len(x)
        b -= 0.001 * grad.mean(0)
    np.savez_compressed(folder / "weights.npz", coef=w, bias=b)
    return {"rows": len(x), "sha256": sha(folder / "weights.npz")}


def evaluate(t, folder=None):
    if t == "basic":
        if folder is None:
            return score(model()[1])
        return evaluate_basic(folder)["metrics"]
    x, y, w, b = vectors(t)
    if folder:
        with np.load(folder / "weights.npz", allow_pickle=False) as z:
            if w.shape != z["coef"].shape or b.shape != z["bias"].shape:
                raise ValueError("Wrong head")
            w, b = z["coef"], z["bias"]
    logits = x[50100:] @ w.T + b
    if not np.isfinite(logits).all():
        raise ValueError("Bad inference")
    pred = logits.argmax(1)
    return dict(
        accuracy=float(accuracy_score(y[50100:], pred)),
        macro_f1=float(
            f1_score(
                y[50100:], pred, average="macro", labels=list(range(8)), zero_division=0
            )
        ),
    )


def versions(t):
    NAME = FAMILY + t
    return call(
        "GET",
        ML + "/api/2.0/mlflow/model-versions/search",
        params={"filter": f"name='{NAME}'"},
    ).get("model_versions", [])


def register(t, folder, gate):
    ROOT = directory(t)
    NAME = FAMILY + t
    if folder.name == "baseline" or not (ROOT / "v1.json").exists():
        raise ValueError("Use the existing registered 50K baseline")
    experiment = "K3s-single-emotion-50k-v1"
    found = ml(
        "experiments/search", filter=f"name = '{experiment}'", max_results=10
    ).get("experiments", [])
    eid = (
        found[0]["experiment_id"]
        if found
        else ml("experiments/create", name=experiment)["experiment_id"]
    )
    path = folder / "run.json"
    if not path.exists():
        info = ml(
            "runs/create",
            experiment_id=eid,
            start_time=int(time() * 1000),
            run_name=folder.name,
        )["run"]["info"]
        save(path, info)
    info = read(path)
    rid = info["run_id"]
    now = int(time() * 1000)
    uri = info["artifact_uri"].rstrip("/")
    if not uri.startswith("mlflow-artifacts:/"):
        raise ValueError("Expected proxied artifacts")
    key = uri.split(":", 1)[1].strip("/") + "/weights.npz"
    if not re.fullmatch(r"[0-9]+/[a-f0-9]{32}/artifacts/weights.npz", key):
        raise ValueError("Invalid artifact key")
    url = ML + "/api/2.0/mlflow-artifacts/artifacts/" + key
    data = (folder / "weights.npz").read_bytes()
    if hashlib.sha256(data).hexdigest() != gate["sha256"]:
        raise ValueError("Changed weights")
    call("PUT", url, data=data, headers={"Content-Type": "application/octet-stream"})
    if requests.get(url, timeout=20).content != data:
        raise ValueError("MLflow artifact mismatch")
    upload = read(folder / "request.json").get("upload")
    params = dict(
        dataset_sha=DATA_SHA,
        feature_sha=SPECS[t][1],
        base_sha=SPECS[t][-1],
        pipeline="head-v2",
        tier=t,
        rows=50100,
        synthetic_rows=100,
        validation_rows=407,
        base_version=BASE,
        compared_to=gate["reference_version"],
        gate="pass" if gate["passed"] else "blocked",
        weights=gate["sha256"],
        margin=MARGIN,
    )
    if upload:
        params.update(pipeline="head-upload-v1", synthetic_rows=0, rows=50000+upload["accepted"],
                      base_dataset_sha=DATA_SHA, upload_sha=upload["file_sha"],
                      upload_feature_sha=upload["feature_sha"], uploaded_rows=upload["accepted"],
                      distribution=json.dumps(upload["counts"], sort_keys=True),
                      dataset_sha=hashlib.sha256((DATA_SHA + upload["feature_sha"]).encode()).hexdigest())
    ml(
        "runs/log-batch",
        run_id=rid,
        params=[dict(key=k, value=str(v)) for k, v in params.items()],
        metrics=[
            dict(key=k, value=v, step=0, timestamp=now)
            for k, v in gate["metrics"].items()
        ],
    )
    ml("runs/update", run_id=rid, end_time=now, status="FINISHED")
    existing = versions(t)
    if not existing:
        registered = call("GET", ML + "/api/2.0/mlflow/registered-models/search").get(
            "registered_models", []
        )
        if not any(r["name"] == NAME for r in registered):
            ml("registered-models/create", name=NAME)
    version = next((v for v in existing if v["run_id"] == rid), None)
    if not version:
        version = ml(
            "model-versions/create",
            name=NAME,
            source=uri + "/weights.npz",
            run_id=rid,
            tags=[dict(key=k, value=str(v)) for k, v in params.items()],
        )["model_version"]
    num = str(version["version"])
    if int(num) < 2:
        raise ValueError("Expected a new candidate")
    item = dict(
        name=NAME,
        version=num,
        run_id=rid,
        artifact=key,
        metrics=gate["metrics"],
        compared_to=gate["reference_version"],
        gate=gate["passed"],
        upload=upload,
        gate_failures=[k for k in ("accuracy", "macro_f1")
                       if gate["metrics"][k] < gate["reference"][k] - MARGIN],
        sha256=gate["sha256"],
        run=folder.name,
        label="single-50k-v" + num,
    )
    save(ROOT / ("v" + num + ".json"), item)
    return item


def state(t):
    file = directory(t) / "active.json"
    if file.exists():
        return read(file)
    return dict(version="1", digest=V1, previous=None, archived=[])


def registry(t):
    service, pin, rid, file, checksum = SPECS[t]
    root = directory(t)
    root.mkdir(exist_ok=True)
    found = {str(v["version"]): v for v in versions(t)}
    v = found.get("1", {})
    if (
        v.get("run_id") != rid
        or v.get("source") != f"mlflow-artifacts:/3/{rid}/artifacts/{t}"
        or v.get("status") != "READY"
    ):
        raise HTTPException(409, "Baseline identity mismatch")
    if not (root / "v1.json").exists():
        if sha(Path("/app/artifacts") / t / file) != checksum:
            raise ValueError("Baseline mismatch")
        item = dict(
            name=FAMILY + t,
            version="1",
            run_id=rid,
            artifact=f"3/{rid}/artifacts/{t}/{file}",
            metrics=evaluate(t),
            gate=True,
            sha256=checksum,
            run="baseline",
            label=BASE,
        )
        save(root / "v1.json", item)
    active = state(t)
    live = call("GET", f"http://{service}:8000/metadata")
    items = []
    for path in root.glob("v[0-9]*.json"):
        item = read(path)
        num = item["version"]
        remote = found.get(num, {})
        if remote.get("run_id") != item["run_id"] or remote.get("status") != "READY":
            continue
        if num == active["version"]:
            ok = (
                live["tier"] == t
                and live["model_version"] == item["label"]
                and (num == "1" or live.get("weights_sha256") == item["sha256"])
            )
            stage = "Production" if ok else "Verifying"
        elif num == active["previous"]:
            stage = "Rollback"
        elif num in active["archived"]:
            stage = "Archived"
        else:
            stage = "Candidate" if item["gate"] else "Blocked"
        items.append({**item, "current_stage": stage, "tier_label": t.upper()})
    return sorted(items, key=lambda v: int(v["version"]), reverse=True)


def gate(t, folder, baseline):
    metrics = evaluate(t, folder)
    return dict(
        metrics=metrics,
        passed=bool(passes(metrics, baseline["metrics"])),
        reference=baseline["metrics"],
        reference_version=baseline["version"],
        margin=MARGIN,
        val_rows=407,
        sha256=sha(folder / "weights.npz"),
    )


def production(items):
    current = next((m for m in items if m["current_stage"] == "Production"), None)
    if not current:
        raise HTTPException(409, "Unverified production")
    return current


def release(t, version, user):
    if PENDING.exists():
        raise HTTPException(409, "Rollout pending")
    items = registry(t)
    current = production(items)
    target = next((m for m in items if m["version"] == version), None)
    if not target or target["current_stage"] not in ("Rollback", "Candidate"):
        raise HTTPException(409, "Invalid transition")
    old = state(t)
    digest = None
    if target["current_stage"] == "Rollback":
        digest = old["previous_digest"]
    else:
        check = gate(t, directory(t) / target["run"], current)
        if check["sha256"] != target["sha256"] or not check["passed"]:
            raise HTTPException(409, "Gate blocked")
    event = dict(
        id=uuid4().hex,
        time=int(time() * 1000),
        user=user,
        tier=t,
        previous=current["version"],
        previous_digest=old["digest"],
        version=version,
        sha256=target["sha256"],
        artifact=target["artifact"],
        status="queued",
        digest=digest,
    )
    save(PENDING, event)
    return event


@api.get("/ready")
def ready():
    return {"ready": True, "data": BUNDLE.is_file()}


@api.post("/task/{step}")
def task(step: str, body: dict, x_dag: str = Header()):
    require(x_dag, "DAG_TOKEN")
    run = body["run"]
    if not re.fullmatch("demo_(basic|pro|vip)_[0-9a-f]{32}", run):
        raise HTTPException(400, "Use Training Management")
    t = run.split("_")[1]
    folder = directory(t) / run
    if not (folder / "request.json").is_file():
        raise HTTPException(403, "Unknown request")
    if step == "validate":
        if t == "basic":
            matrix("train", 50000)
        else:
            vectors(t)
        matrix("val", 407)
        extra = upload_batch.extra(t, folder)
        return dict(training=50000, validation=407, extra=len(extra[1]) if extra else 100)
    if step == "train":
        return fit(folder) if t == "basic" else fit_head(t, folder)
    if step == "gate":
        result = gate(t, folder, production(registry(t)))
        save(folder / "gate.json", result)
        return result
    if step == "register":
        return register(t, folder, read(folder / "gate.json"))
    raise HTTPException(404)


@api.post("/control/{action}")
def control(action: str, body: dict, x_key: str = Header()):
    require(x_key, "LIFECYCLE_TOKEN")
    if action == "preview":
        return upload_batch.preview(ROOT, DATA_SHA, SPECS, body)
    if action == "models":
        with LOCK:
            return [v for t in SPECS for v in registry(t)]
    if action == "history":
        return sorted(
            [read(f) for f in ROOT.glob("event-*.json")]
            + (
                [read(ROOT / "pending.json")]
                if (ROOT / "pending.json").exists()
                else []
            ),
            key=lambda r: r["time"],
            reverse=True,
        )[:25]
    if action == "runs":
        runs = [
            r
            for r in airflow("GET")["dag_runs"]
            if (r.get("conf") or {}).get("data_source") in ("validated_50k_plus_100", "uploaded_50k")
        ]
        for r in runs:
            run = r["dag_run_id"]
            if re.fullmatch("demo_((basic|pro|vip)_)?[a-f0-9]{32}", run):
                path = directory(r["conf"].get("tier", "basic")) / run / "run.json"
                if path.exists():
                    r["mlflow_id"] = read(path)["run_id"]
        return runs
    with LOCK:
        if action == "train":
            if (
                body.get("data_source") != "validated_50k_plus_100"
                and not upload_batch.valid_id(body.get("data_source"))
                or body.get("tier") not in SPECS
            ):
                raise HTTPException(409, "Only the approved 50K batch is supported")
            t = body["tier"]
            production(registry(t))
            if PENDING.exists():
                raise HTTPException(409, "Release in progress")
            if any(
                r["state"] in ("queued", "running") for r in airflow("GET")["dag_runs"]
            ):
                raise HTTPException(409, "Another DAG is running")
            run = "demo_" + t + "_" + uuid4().hex
            folder = directory(t) / run
            request = {k: body[k] for k in ("tier", "user", "project_id", "data_source")}
            if upload_batch.valid_id(body["data_source"]):
                request["upload"] = upload_batch.claim(ROOT, body, folder)
                request["data_source"] = "uploaded_50k"
            else:
                folder.mkdir()
            body = request
            save(folder / "request.json", body)
            return airflow("POST", dict(dag_run_id=run, logical_date=None, conf=body))
        if action == "release":
            t = body.get("model_name", "").removeprefix(FAMILY)
            if t not in SPECS or body["model_name"] != FAMILY + t:
                raise HTTPException(409, "Unexpected release family")
            return release(t, body["version"], body["user"])
    raise HTTPException(404)
