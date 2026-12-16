"""Publish the four source-built GCP apps. Never rebuild the pinned 15K bundle."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess as sp
from tempfile import TemporaryDirectory

import yaml

SERVICES = ("collector", "crawler", "backend", "frontend")
HOST = "10.43.0.99"
REGISTRY = HOST + "/mlops/"
OVERLAY = Path(os.environ.get("GITOPS_CHECKOUT", "gitops-checkout")) / "k8s/overlays/gcp-harbor"
STATE = OVERLAY / "service-trees.json"
MANIFEST = OVERLAY / "kustomization.yaml"
PODMAN = ["podman", "--cgroup-manager=cgroupfs", "--events-backend=file"]


def plan(previous, current, force):
    return [s for s in SERVICES if force or previous.get(s) != current[s]]


def replace_digest(content, service, digest):
    if service not in SERVICES or not re.fullmatch(r"sha256:[0-9a-f]{64}", digest):
        raise ValueError("Invalid service or digest")
    # Keep the overlay's comments, unrelated tags and patches byte-for-byte.
    pattern = (r"(?m)^(  newName: " + re.escape(REGISTRY + service)
               + r"\n  digest: )sha256:[0-9a-f]{64}$")
    result, count = re.subn(pattern, lambda m: m[1] + digest, content)
    if count != 1:
        raise ValueError(f"Expected one pinned Harbor image for {service}")
    return result


def render(overlay=OVERLAY):
    docs = sp.check_output(["kubectl", "kustomize", str(overlay)])
    return {d["metadata"]["name"]: d["spec"]["template"]["spec"]["containers"][0]["image"]
            for d in yaml.safe_load_all(docs) if d and d["kind"] == "Deployment"}


def expected_images(current, service, digest):
    # Only these two additional workloads intentionally follow the backend.
    # Evidently and the model tiers have their own immutable pins.
    expected = dict(current)
    expected[service] = REGISTRY + service + "@" + digest
    if service == "backend":
        for name in ("model-router", "prediction-gateway"):
            if name in current:
                if current[name] != current[service]:
                    raise ValueError(f"Unexpected independent image for {name}")
                expected[name] = expected[service]
    return expected


def build(images):
    for service, image in images.items():
        print("Building", image, flush=True)
        # Podman 4 does not reliably invalidate RUN cache when bind inputs change.
        # The runner blocks GCE's metadata address (also the VM resolver).
        # Resolve public package hosts only inside the isolated build.
        sp.run([*PODMAN, "build", "--dns=8.8.8.8", "--dns=8.8.4.4",
                "--layers=false", "--no-cache", "--pull=missing",
                "--tag", image, service], check=True)


def publish(images):
    user = os.environ.pop("HARBOR_USER")
    password = os.environ.pop("HARBOR_PASS")
    if not user or not password:
        raise ValueError("Missing Harbor CI robot")
    target = render()
    text = MANIFEST.read_text()
    with TemporaryDirectory() as tmp:
        auth = str(Path(tmp) / "auth.json")
        sp.run([*PODMAN, "login", "--authfile", auth, "--username", user,
                "--password-stdin", HOST], input=password.encode(), check=True)
        for service, image in images.items():
            out = Path(tmp) / service
            sp.run([*PODMAN, "push", "--authfile", auth, "--digestfile", str(out),
                    image, "docker://" + image], check=True)
            digest = out.read_text().strip()
            text = replace_digest(text, service, digest)
            target = expected_images(target, service, digest)
            print(service, digest)
    MANIFEST.write_text(text)
    if render() != target:
        raise ValueError("Unexpected deployment images after rendering")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("phase", choices=("build", "publish"))
    parser.add_argument("--preview", action="store_true")
    parser.add_argument("--all", action="store_true")
    args = parser.parse_args()
    sha = os.environ["GITHUB_SHA"]
    if not re.fullmatch("[0-9a-f]{40}", sha):
        raise ValueError("Bad revision")
    current = {s: sp.check_output(["git", "rev-parse", sha + ":" + s],
                                  text=True).strip() for s in SERVICES}
    previous = json.loads(STATE.read_text()) if STATE.exists() else {}
    selected = plan(previous, current, args.all or os.environ["GITHUB_EVENT_NAME"] == "workflow_dispatch")
    images = {s: REGISTRY + s + ":" + sha for s in selected}
    print("Release:", images or "no service changes", flush=True)
    if args.preview:
        for service in selected:
            replace_digest(MANIFEST.read_text(), service, "sha256:" + "0"*64)
    elif args.phase == "build":
        build(images)
    elif images:
        publish(images)
        STATE.write_text(json.dumps(current, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
