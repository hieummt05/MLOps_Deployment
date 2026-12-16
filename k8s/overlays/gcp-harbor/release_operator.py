"""Narrow signed API for a GitHub runner. No GitHub credentials on K3s."""

from pathlib import Path
import json, os, hashlib, hmac, re, secrets, time
from threading import Lock
from fastapi import FastAPI, HTTPException, Header, Response
import requests
import trainer as tr

api = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
SA = Path("/var/run/secrets/kubernetes.io/serviceaccount")
LOCK = Lock()
KEY = os.environ["RELEASE_KEY"].encode()
P = tr.PENDING


def resource(path):
    return tr.call(
        "GET",
        "https://kubernetes.default.svc" + path,
        headers={"Authorization": "Bearer " + (SA / "token").read_text()},
        verify=str(SA / "ca.crt"),
    )


def verify(e):
    t = e["tier"]
    reverting = e["status"] == "recovering"
    version = e["previous"] if reverting else e["version"]
    digest = e["previous_digest"] if reverting else e["digest"]
    item = tr.read(tr.directory(t) / ("v" + version + ".json"))
    status = resource(
        "/apis/argoproj.io/v1alpha1/namespaces/argocd/applications/mlops-sentiment-gcp"
    )["status"]
    sync = status["sync"]
    if (
        sync["revision"] != e["revision"]
        or sync["status"] != "Synced"
        or status["health"]["status"] != "Healthy"
    ):
        return False
    name = {"basic": "model-service", "pro": "model-pro", "vip": "model-vip"}[t]
    deploy = resource("/apis/apps/v1/namespaces/mlops-sentiment/deployments/" + name)
    spec = deploy["spec"]
    st = deploy["status"]
    if (
        not spec["template"]["spec"]["containers"][0]["image"].endswith("@" + digest)
        or st["observedGeneration"] != deploy["metadata"]["generation"]
        or spec["replicas"] < 1
        or any(
            st.get(k) != spec["replicas"]
            for k in ("updatedReplicas", "availableReplicas", "replicas")
        )
    ):
        return False
    url = "http://" + tr.SPECS[t][0] + ":8000"
    meta = tr.call("GET", url + "/metadata")
    pred = tr.call("POST", url + "/predict", params={"review": "Great app"})
    for info in (meta, pred):
        if info["tier"] != t or info["model_version"] != item["label"]:
            return False
        if version != "1" and info.get("weights_sha256") != item["sha256"]:
            return False
    if len(pred.get("emotion_labels", [])) != 1 or len(pred.get("scores", {})) != 8:
        return False
    tr.ml(
        "registered-models/alias", name=tr.FAMILY + t, alias="champion", version=version
    )
    if not reverting:
        old = tr.state(t)
        if old.get("request") != e["id"]:
            if old["version"] != e["previous"]:
                raise ValueError("State changed")
            archived = set(old["archived"])
            if old["previous"]:
                archived.add(old["previous"])
            archived.discard(version)
            tr.save(
                tr.directory(t) / "active.json",
                dict(
                    request=e["id"],
                    version=version,
                    digest=digest,
                    previous=e["previous"],
                    previous_digest=e["previous_digest"],
                    archived=sorted(archived),
                ),
            )
    return True


def finish(e, status, reason):
    e.update(status=status, reason=reason, finished_at=int(time.time() * 1000))
    tr.save(tr.ROOT / ("event-" + e["id"] + ".json"), e)
    P.unlink()
    return e


def step(body):
    if not P.exists():
        return {}
    e = tr.read(P)
    action = body["action"]
    status = e["status"]
    now = int(time.time())
    if status == "halted":
        return e
    if action == "claim":
        if status == "queued":
            e.update(status="published" if e.get("digest") else "building", started=now)
        e["workflow"] = str(int(body["workflow"]))
    elif e["id"] != body.get("id") or e["workflow"] != body.get("workflow"):
        raise HTTPException(409)
    elif (
        action == "publish"
        and status == "building"
        and re.fullmatch("sha256:[a-f0-9]{64}", body["digest"])
    ):
        e.update(status="published", digest=body["digest"])
    elif (
        action == "revision"
        and status in ("published", "recovering")
        and re.fullmatch("[a-f0-9]{40}", body["revision"])
    ):
        e.update(
            status="recovering" if status == "recovering" else "deploying",
            revision=body["revision"],
            since=now,
        )
    elif (
        action == "check"
        and status in ("deploying", "verifying", "recovering")
        and e.get("revision")
    ):
        if status == "deploying":
            e.update(status="verifying")
        else:
            try:
                ok = verify(e)
            except Exception as ex:
                print("Verification pending:", type(ex).__name__, flush=True)
                ok = False
            if ok:
                if status == "recovering":
                    return finish(e, "failed", "Recovered previous digest and champion")
                return finish(
                    e,
                    "success",
                    "Synced, Healthy, rollout, serving and alias confirmed",
                )
            if now - e["since"] > 480:
                if status == "recovering":
                    e.update(status="halted", reason="Recovery not verified")
                else:
                    e.update(status="recovering", failed_revision=e.pop("revision"))
    elif action == "failed" and status == "building":
        return finish(e, "failed", "Build failed before GitOps update")
    elif action == "halt":
        e.update(
            status="halted", reason="Unexpected GitOps state; manual review required"
        )
    else:
        raise HTTPException(409)
    tr.save(P, e)
    return e


def sign(data):
    return hmac.new(
        KEY, json.dumps(data, sort_keys=True).encode(), hashlib.sha256
    ).hexdigest()


@api.post("/step")
def advance(body: dict, x_signature: str = Header()):
    if (
        not secrets.compare_digest(sign(body), x_signature)
        or abs(time.time() - body["time"]) > 60
    ):
        raise HTTPException(403)
    with LOCK:
        result = dict(nonce=body["nonce"], event=step(body))
        return Response(
            content=json.dumps(result),
            media_type="application/json",
            headers={"X-Signature": sign(result)},
        )
