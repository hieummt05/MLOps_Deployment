"""Build once per image and edit only the selected deploy overlay, never main/k8s."""
import argparse
from pathlib import Path
import re
import subprocess

import yaml

REGISTRIES = {
    "local": "localhost:30080/mlops",
    "gcp": "asia-southeast1-docker.pkg.dev/core-trees-517508-d5/mlops-k3s",
}
MODELS = {
    "Sentiment_Basic_Model": "model-service",
    "Sentiment_Standard_Model": "model-standard",
    "Sentiment_Pro_Model": "model-pro",
    "Sentiment_Premium_Model": "model-premium",
    "Sentiment_Vip_Model": "model-vip",
    "Sentiment_Router_Model": "model-router",
}
APPS = ("backend", "frontend", "crawler", "collector", "mlflow-server")
DOCKERFILES = {name: (name, "Dockerfile") for name in APPS}
DOCKERFILES.update({
    "model-service": ("model", "Dockerfile"),
    "spotify-monitoring": ("model", "monitoring/Dockerfile"),
    "sentiment-trainer": ("model", "Dockerfile.train"),
})


def changed_images(paths):
    images = set()
    for path in paths:
        prefix = path.split("/")[0]
        if prefix in APPS:
            images.add(prefix)
        if path.startswith("model/monitoring/"):
            images.add("spotify-monitoring")
        elif path.startswith("model/") and path not in ("model/train.py", "model/Dockerfile.train"):
            images.add("model-service")
        if path in ("model/train.py", "model/Dockerfile.train", "model/requirements.txt",
                    "airflow/dags/spotify_train_dag.py"):
            images.add("sentiment-trainer")
    return images


class Dumper(yaml.SafeDumper):
    pass


def string_style(dumper, value):
    return dumper.represent_scalar("tag:yaml.org,2002:str", value,
                                   style="|" if "\n" in value else None)


Dumper.add_representer(str, string_style)


def save(path, value):
    path.write_text(yaml.dump(value, Dumper=Dumper, sort_keys=False, width=120))


def update(overlay, images, tag, model=None, target=None, refresh=None):
    """Images are shared in the registry, but a manual pin affects just one tier."""
    path = overlay / "kustomization.yaml"
    config = yaml.safe_load(path.read_text())
    registry = REGISTRIES[overlay.name]
    expected = {}
    for name in images - {"sentiment-trainer"}:
        services = [name]
        if name == "model-service":
            services = [MODELS[model]] if model else MODELS.values()
        for service in services:
            expected["mlops/" + service] = registry + "/" + name
    for image in config["images"]:
        if image["name"] in expected:
            if image["newName"] != expected.pop(image["name"]):
                raise ValueError("Unexpected registry or image: " + image["name"])
            image["newTag"] = tag
    if expected:
        raise ValueError(f"Missing image aliases: {list(expected)}")
    if images - {"sentiment-trainer"}:
        save(path, config)
    if model:
        pin = overlay / "pins" / (MODELS[model] + ".yaml")
        patch = yaml.safe_load(pin.read_text())
        template = patch["spec"]["template"]
        if patch["metadata"]["name"] != MODELS[model]:
            raise ValueError("Incorrect model pin")
        if target:
            if not re.fullmatch(r"Production|Staging|[1-9][0-9]*", target):
                raise ValueError("Expected Production, Staging or a positive version")
            template["spec"]["containers"][0]["env"] = [{"name": "MODEL_TARGET", "value": target}]
        if refresh:
            template.setdefault("metadata", {}).setdefault("annotations", {})[
                "gitops.mlops/refresh"] = refresh
        save(pin, patch)


def build(images, registry, tag):
    for name in sorted(images):
        context, filename = DOCKERFILES[name]
        # Airflow still references sentiment-trainer:latest outside Argo CD.
        version = "latest" if name == "sentiment-trainer" else tag
        image = f"{registry}/{name}:{version}"
        subprocess.run(["docker", "build", "-f", f"{context}/{filename}",
                        "-t", image, context], check=True)
        subprocess.run(["docker", "push", image], check=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("checkout", type=Path)
    parser.add_argument("--environment", choices=REGISTRIES, default="local")
    parser.add_argument("--mode", choices=("changes", "all", "model", "refresh"), required=True)
    parser.add_argument("--before", default="")
    parser.add_argument("--sha", required=True)
    parser.add_argument("--model", default="")
    parser.add_argument("--target", default="")
    parser.add_argument("--run", default="")
    parser.add_argument("--publish", action="store_true",
                        help="Build and push images after validation; Git push is a separate step")
    args = parser.parse_args()
    if not re.fullmatch("[a-f0-9]{40}", args.sha):
        parser.error("Invalid source SHA")
    model = target = refresh = None
    if args.mode == "model":
        if args.model not in MODELS or not args.target:
            parser.error("A registered tier and target are required")
        model, target = args.model, args.target
        images = {"model-service"}
    elif args.mode == "refresh":
        if not re.fullmatch("[0-9]+-[0-9]+", args.run):
            parser.error("Expected run ID and attempt")
        model, refresh = "Sentiment_Basic_Model", args.run
        images = set()
    elif args.mode == "all" or args.before == "0" * 40:
        images = set(DOCKERFILES)
    else:
        if not re.fullmatch("[a-f0-9]{40}", args.before):
            parser.error("Invalid previous SHA")
        paths = subprocess.check_output(
            ["git", "diff", "--no-renames", "--name-only", "-z", args.before, args.sha, "--"]
        ).decode().split("\0")
        images = changed_images(paths)
    if args.environment == "gcp":
        images.discard("sentiment-trainer")
    overlay = args.checkout / "k8s" / "overlays" / args.environment
    print("Environment:", args.environment, "Images:", sorted(images), flush=True)
    update(overlay, images, args.sha, model, target, refresh)
    rendered = subprocess.check_output(["kubectl", "kustomize", str(overlay)])
    deployments = {d["metadata"]["name"]: d["spec"]["template"]["spec"]["containers"][0]
                   for d in yaml.safe_load_all(rendered) if d["kind"] == "Deployment"}
    registry = REGISTRIES[args.environment]
    for name in images - {"sentiment-trainer"}:
        services = [{"spotify-monitoring": "evidently-monitoring", "mlflow-server": "mlflow"}.get(name, name)]
        if name == "model-service":
            services = [MODELS[model]] if model else MODELS.values()
        for service in services:
            if deployments[service]["image"] != f"{registry}/{name}:{args.sha}":
                raise ValueError(f"Rendered image mismatch: {service}")
    if target:
        env = deployments[MODELS[model]]["env"]
        if [e.get("value") for e in env if e["name"] == "MODEL_TARGET"] != [target]:
            raise ValueError("Rendered model target mismatch")
    if args.publish:
        build(images, registry, args.sha)


if __name__ == "__main__":
    main()
