"""Trusted GCP runner. Only a job-scoped checkout credential can write Git."""

import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import secrets
import subprocess as sp
import time
import urllib.request
import yaml
import build

ROOT = Path("desired")
OVERLAY = ROOT / "k8s/overlays/gcp-harbor"
MANIFEST = OVERLAY / "kustomization.yaml"
PIN = r"sha256:[a-f0-9]{64}"


def sign(data):
    return hmac.new(
        os.environ["RELEASE_KEY"].encode(),
        json.dumps(data, sort_keys=True).encode(),
        hashlib.sha256,
    ).hexdigest()


def step(action, event=None, **kwargs):
    body = dict(
        action=action,
        workflow=os.environ["GITHUB_RUN_ID"],
        time=int(time.time()),
        nonce=secrets.token_hex(16),
        id=(event or {}).get("id"),
        **kwargs,
    )
    ip = os.environ["OPERATOR_IP"]
    if not re.fullmatch(r"10\.43\.\d{1,3}\.\d{1,3}", ip):
        raise ValueError("Expected ClusterIP")
    req = urllib.request.Request(
        "http://" + ip + ":8012/step",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json", "X-Signature": sign(body)},
    )
    with urllib.request.urlopen(req, timeout=120) as r:
        data = json.load(r)
        if (
            not hmac.compare_digest(sign(data), r.headers.get("X-Signature", ""))
            or data["nonce"] != body["nonce"]
        ):
            raise ValueError("Invalid receipt")
    return data["event"]


def git(*args):
    return sp.check_output(["git", "-C", str(ROOT), *args], text=True).strip()


def patch(text, tier, expected, digest):
    if tier not in ("basic", "pro", "vip") or not all(
        re.fullmatch(PIN, d) for d in (expected, digest)
    ):
        raise ValueError("Unexpected tier or digest")
    pattern = (
        r"(?m)^(      value: 10\.43\.0\.99/mlops/model-service@)("
        + PIN
        + ")( # pin:"
        + tier
        + r")$"
    )
    matches = re.findall(pattern, text)
    if len(matches) != 1 or matches[0][1] not in (expected, digest):
        raise ValueError("Unexpected desired state")
    return re.sub(pattern, lambda m: m[1] + digest + m[3], text)


def deploy(event):
    recovery = event["status"] == "recovering"
    a, b = event["previous_digest"], event["digest"]
    if recovery:
        a, b = b, a
    before = MANIFEST.read_text()
    after = patch(before, event["tier"], a, b)
    if before != after:
        MANIFEST.write_text(after)
        docs = sp.check_output(["kubectl", "kustomize", str(OVERLAY)])
        target = {"basic": "model-service", "pro": "model-pro", "vip": "model-vip"}[
            event["tier"]
        ]
        images = [
            d["spec"]["template"]["spec"]["containers"][0]["image"]
            for d in yaml.safe_load_all(docs)
            if d and d["kind"] == "Deployment" and d["metadata"]["name"] == target
        ]
        if images != ["10.43.0.99/mlops/model-service@" + b]:
            raise ValueError("Render mismatch")
        git("add", "k8s/overlays/gcp-harbor/kustomization.yaml")
        git(
            "-c",
            "user.name=Release Bot",
            "-c",
            "user.email=41898282+github-actions[bot]@users.noreply.github.com",
            "commit",
            "-m",
            f"release: {event['tier']} {event['id']} {b} [skip ci]",
        )
        git("push", "origin", "HEAD:refs/heads/deploy")
    return git("rev-parse", "HEAD")


def main():
    e = step("claim")
    if not e:
        print("No queued release")
        return
    if e["status"] == "building":
        os.environ.update(
            TIER=e["tier"],
            REQUEST_ID=e["id"],
            ARTIFACT=e["artifact"],
            VERSION=e["version"],
            EXPECTED=e["sha256"],
        )
        try:
            build.main()
            receipt = json.loads(Path("basic-digest.json").read_text())
        except Exception:
            step("failed", e)
            raise
        e = step("publish", e, digest=receipt["image"])
    while True:
        print(e["id"], e["tier"], e["status"], flush=True)
        if e["status"] == "success":
            return
        if e["status"] in ("halted", "failed"):
            raise SystemExit("Check release history")
        if e["status"] in ("published", "recovering") and not e.get("revision"):
            try:
                revision = deploy(e)
            except ValueError:
                step("halt", e)
                raise
            e = step("revision", e, revision=revision)
        else:
            time.sleep(8)
            e = step("check", e)


if __name__ == "__main__":
    main()
