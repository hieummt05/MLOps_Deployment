"""Mlops workflows; HTTP handling is in api.routes."""

from clients import mlflow as registry_client, pipelines
from repositories import datasets as dataset_repository
from repositories import predictions as prediction_repository

import os
import math
import re
from datetime import datetime, timezone
from fastapi import HTTPException
from sqlalchemy.orm import Session
from db.models import User
from core.config import AIRFLOW_AUTH, AIRFLOW_URL, MLFLOW_URL
from clients import http as requests
from services import workspace_training
from services.training_csv import parse_training_csv
from services.access import verify_project_access


TIERS = ("basic", "pro", "vip")
DEMO_BATCH = "validated_50k_plus_100"


def lifecycle(action, **data):
    url = os.environ["LIFECYCLE_URL"]
    try:
        response = requests.post(
            url + "/control/" + action, json=data,
            headers={"X-Key": os.environ["LIFECYCLE_TOKEN"]}, timeout=90 if action == "preview" else 35,
        )
        if action in ("preview", "train") and response.status_code in (410, 422, 429):
            detail = response.json().get("detail")
            raise HTTPException(response.status_code, detail if isinstance(detail, str) else "Invalid upload")
        if response.status_code == 409:
            raise HTTPException(409, "Release blocked or another operation is pending")
        if response.status_code != 200:
            raise HTTPException(502, f"Lifecycle {action} failed ({response.status_code})")
        return response.json()
    except (OSError, ValueError, KeyError) as exc:
        raise HTTPException(502, "Lifecycle service unavailable") from exc


def metric(value):
    return value if type(value) in (float, int) and math.isfinite(value) else None


def normalized_metrics(raw):
    def first(*keys):
        return next((metric(raw[k]) for k in keys if metric(raw.get(k)) is not None), None)

    macro = first("macro_f1_8", "macro_f1", "f1_macro")
    return {"accuracy": first("accuracy", "val_accuracy", "acc"),
            "macro_f1": macro, "f1": macro if macro is not None else first("f1_score", "f1"),
            "precision": first("precision", "precision_score"),
            "latency": first("latency", "latency_ms", "inference_time")}


def get_mlflow_metrics_internal(model_name, version, *, strict=False):
    try:
        v_res = registry_client.model_version(model_name, version)
        run_id = v_res.get("model_version", {}).get("run_id")
        if strict and not run_id:
            if v_res.get("error_code") == "RESOURCE_DOES_NOT_EXIST":
                raise HTTPException(404, "Model version not found")
            raise HTTPException(502, "Invalid registry response")
        if not run_id:
            return {"accuracy": None, "f1": None, "precision": None, "latency": None}
        r_res = registry_client.run(run_id)
        if strict and "run" not in r_res:
            raise HTTPException(502, "Run unavailable")
        metrics = r_res.get("run", {}).get("data", {}).get("metrics", [])
        m = {
            met["key"].lower(): metric(met.get("value"))
            for met in metrics
        }
        result = normalized_metrics(m)
        if not strict and result["macro_f1"] is None:
            result.pop("macro_f1")
        return result
    except HTTPException:
        raise
    except Exception as exc:
        if strict:
            raise HTTPException(502, "Registry unavailable") from exc
        return {"accuracy": None, "f1": None, "precision": None, "latency": None}


def get_models(current_user: User = None):
    if current_user.role not in ["admin", "ai_engineer", "analyst"]:
        raise HTTPException(status_code=403)
    if os.getenv("LIFECYCLE_URL"):
        models = lifecycle("models")
        if not isinstance(models, list):
            raise HTTPException(502, "Invalid lifecycle registry")
        normalized = []
        for row in models:
            if not isinstance(row, dict) or not row.get("name") or "version" not in row:
                raise HTTPException(502, "Invalid lifecycle model")
            raw = row.get("metrics") or {}
            if not isinstance(raw, dict):
                raise HTTPException(502, "Invalid lifecycle metrics")
            metrics = normalized_metrics(raw)
            normalized.append({**row, "metrics": {**raw, **metrics}})
        workspace_training.annotate(row.get("upload") for row in normalized)
        return normalized
    tier_names = [
        "Sentiment_Basic_Model",
        "Sentiment_Pro_Model",
        "Sentiment_Vip_Model",
    ]
    latest_models = []
    try:
        for name in tier_names:
            v_res = registry_client.versions(name)
            versions = v_res.get("model_versions", [])
            if versions:
                # Sort by version number (descending) to get the latest
                latest_v = sorted(
                    versions, key=lambda x: int(x["version"]), reverse=True
                )[0]
                metrics = get_mlflow_metrics_internal(name, latest_v["version"])
                # Tag it with the tier name for frontend UI
                tier_label = (
                    name.replace("Sentiment_", "").replace("_Model", "").upper()
                )
                latest_models.append(
                    {**latest_v, "metrics": metrics, "tier_label": tier_label}
                )
        return latest_models
    except Exception as e:
        print(f"MLflow Fetch Error: {e}")
        return []


def compare_models(
    v1: str,
    v2: str,
    m1_name: str = "Sentiment_Basic_Model",
    m2_name: str = "Sentiment_Basic_Model",
    current_user: User = None,
):
    if current_user.role not in ["admin", "ai_engineer", "analyst"]:
        raise HTTPException(status_code=403)
    records = get_models(current_user) if os.getenv("LIFECYCLE_URL") else None

    def lookup(name, version):
        if records is None:
            return get_mlflow_metrics_internal(name, version, strict=True)
        for record in records:
            if (record["name"], str(record["version"])) == (name, str(version)):
                metrics = record["metrics"]
                return {k: metric(metrics.get(k)) for k in
                        ("accuracy", "f1", "macro_f1", "precision", "latency")}
        raise HTTPException(404, "Model version not found")

    met1, met2 = lookup(m1_name, v1), lookup(m2_name, v2)
    return {
        "model1": {
            **met1,
            "version": v1,
            "name": m1_name,
            "latency": f"{met1['latency']}ms" if met1["latency"] is not None else None,
        },
        "model2": {
            **met2,
            "version": v2,
            "name": m2_name,
            "latency": f"{met2['latency']}ms" if met2["latency"] is not None else None,
        },
    }


def deploy_model(version: str, model_name: str, current_user: User = None):
    if current_user.role not in ["admin", "ai_engineer"]:
        raise HTTPException(status_code=403)
    if not os.getenv("LIFECYCLE_URL"):
        raise HTTPException(503, "Gated release controller is not configured")
    if model_name not in {"Emotion-50K-"+t for t in TIERS} or not re.fullmatch(r"[1-9][0-9]*", version):
        raise HTTPException(400, "Unknown release")
    return lifecycle("release", model_name=model_name, version=version, user=current_user.username)


def build_deploy(version: str, current_user: User = None):
    if current_user.role not in ["admin", "ai_engineer"]:
        raise HTTPException(status_code=403)
    raise HTTPException(410, "Use the gated release endpoint, not legacy local build")


def get_datasets(project_id: int = None, db: Session = None, current_user: User = None):
    if project_id and project_id != 0:
        verify_project_access(project_id, current_user, db)

    if os.getenv("LIFECYCLE_URL"):
        return [{"name": "50K + 100 labeled synthetic reviews", "source": DEMO_BATCH, "count": 50100}]

    # 1. Standard MongoDB logs
    datasets = [
        {
            "name": "Live Predictions Log",
            "source": "mongodb_logs",
            "count": prediction_repository.count_documents(
                {"project_id": project_id} if project_id else {}
            ),
        }
    ]

    # 2. Dedicated Training Datasets Collection
    try:
        train_col = dataset_repository
        distinct_names = train_col.distinct("dataset_name")
        for name in distinct_names:
            count = train_col.count_documents({"dataset_name": name})
            datasets.append(
                {
                    "name": f"Dataset: {name}",
                    "source": f"mongo_train:{name}",
                    "count": count,
                }
            )
    except:
        pass

    return datasets


def workspace_batches(project_id, current_user, db):
    check_training(project_id, None, current_user, db, workspace=True)
    return workspace_training.batches(project_id)


def workspace_preview(project_id, dataset_name, tier, current_user, db):
    check_training(project_id, tier, current_user, db, workspace=True)
    batch = workspace_training.snapshot(project_id, dataset_name)
    result = lifecycle("preview", project_id=project_id, user=current_user.username,
                       user_id=current_user.id, tier=tier, **batch)
    if result.get("file_sha") != batch["file_sha"]:
        raise HTTPException(502, "Workspace preview checksum mismatch")
    workspace_training.remember_preview(result, project_id, tier, current_user.id, dataset_name, batch)
    return {**result, "workspace_id": project_id, "batch": dataset_name}


def preview(file, project_id, tier, current_user, db):
    check_training(project_id, tier, current_user, db)
    result = lifecycle("preview", project_id=project_id, user=current_user.username,
                     user_id=current_user.id, tier=tier, **parse_training_csv(file))
    if project_id:
        workspace_training.remember_preview(result, project_id, tier, current_user.id)
    return result


def check_training(project_id, tier, current_user, db, *, workspace=False):
    if current_user.role not in ("admin", "ai_engineer"):
        raise HTTPException(403)
    if not os.getenv("LIFECYCLE_URL"):
        raise HTTPException(503, "Training controller is not configured")
    if project_id < 0 or (workspace and not project_id) or (tier is not None and tier not in TIERS):
        raise HTTPException(422, "Select a workspace and Basic, Pro or VIP.")
    verify_project_access(project_id, current_user, db)


def train(
    dataset_source: str,
    project_id: int,
    tier: str = "basic",
    current_user: User = None,
    db: Session = None,
):
    check_training(project_id, tier, current_user, db)
    if dataset_source != DEMO_BATCH and not re.fullmatch(r"upload_[0-9a-f]{32}", dataset_source):
        raise HTTPException(400, "Choose the demo batch or validate a CSV first.")
    if project_id and dataset_source != DEMO_BATCH:
        workspace_training.check_preview(dataset_source, project_id, tier, current_user.id)
    run = lifecycle("train", data_source=dataset_source, project_id=project_id,
                    tier=tier, user=current_user.username, user_id=current_user.id)
    return {"status": "queued", "message": run["dag_run_id"]}


def airflow_runs(current_user: User = None):
    if current_user.role not in ["admin", "ai_engineer", "analyst"]:
        raise HTTPException(status_code=403)
    if os.getenv("LIFECYCLE_URL"):
        runs = lifecycle("runs")
        workspace_training.annotate(r["conf"].get("upload") for r in runs)
        return [{"dag_run_id": r["dag_run_id"], "state": r["state"],
                 "execution_date": r.get("start_date") or r.get("run_after"),
                 "conf": {"data_source": r["conf"].get("data_source", DEMO_BATCH),
                          "upload": r["conf"].get("upload"), "tier": r["conf"].get("tier", "basic"),
                 "run_id": r.get("mlflow_id"), "finished": r.get("end_date")}} for r in runs]
    try:
        return pipelines.airflow_runs()
    except:
        return []


def github_runs(current_user: User = None):
    if current_user.role not in ["admin", "ai_engineer", "analyst"]:
        raise HTTPException(status_code=403)
    if os.getenv("LIFECYCLE_URL"):
        return [{"id": r["id"], "path": "basic_release.yml", "status": r["status"],
                 "created_at": datetime.fromtimestamp(r["time"]/1000, timezone.utc).isoformat(),
                 "name": f"{r.get('tier', 'basic').upper()} v{r['previous']} → v{r['version']} · {r['user']}",
                 "html_url": "https://github.com/hieummt05/MLOps_Deployment/actions/"+(
                     "runs/"+str(r["workflow"]) if r.get("workflow") else "workflows/basic_release.yml")}
                for r in lifecycle("history")]
    try:
        # Fetch all runs to allow frontend filtering
        return pipelines.github_runs()
    except:
        return []
