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
from services.access import verify_project_access


TIERS = ("basic", "pro", "vip")
DEMO_BATCH = "validated_50k_plus_100"


def lifecycle(action, **data):
    url = os.environ["LIFECYCLE_URL"]
    try:
        response = requests.post(
            url + "/control/" + action, json=data,
            headers={"X-Key": os.environ["LIFECYCLE_TOKEN"]}, timeout=35,
        )
        if response.status_code == 409:
            raise HTTPException(409, "Release blocked or another operation is pending")
        if response.status_code != 200:
            raise HTTPException(502, f"Lifecycle {action} failed ({response.status_code})")
        return response.json()
    except (OSError, ValueError, KeyError) as exc:
        raise HTTPException(502, "Lifecycle service unavailable") from exc


def get_mlflow_metrics_internal(model_name, version):
    try:
        v_res = registry_client.model_version(model_name, version)
        run_id = v_res.get("model_version", {}).get("run_id")
        if not run_id:
            return {"accuracy": None, "f1": None, "precision": None, "latency": None}
        r_res = registry_client.run(run_id)
        metrics = r_res.get("run", {}).get("data", {}).get("metrics", [])
        m = {
            met["key"].lower(): (
                round(met["value"], 3)
                if isinstance(met.get("value"), (int, float))
                and not isinstance(met["value"], bool)
                and math.isfinite(met["value"])
                else None
            )
            for met in metrics
        }
        return {
            "accuracy": m.get("accuracy", m.get("val_accuracy", m.get("acc"))),
            "f1": m.get("f1_score", m.get("f1", m.get("weighted f1"))),
            "precision": m.get("precision", m.get("precision_score")),
            "latency": m.get("latency", m.get("inference_time")),
        }
    except:
        return {"accuracy": None, "f1": None, "precision": None, "latency": None}


def get_models(current_user: User = None):
    if current_user.role not in ["admin", "ai_engineer", "analyst"]:
        raise HTTPException(status_code=403)
    if os.getenv("LIFECYCLE_URL"):
        return [{**m, "metrics": {**m["metrics"], "f1": m["metrics"]["macro_f1"]}}
                for m in lifecycle("models")]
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
    met1 = get_mlflow_metrics_internal(m1_name, v1)
    met2 = get_mlflow_metrics_internal(m2_name, v2)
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


def train(
    dataset_source: str,
    project_id: int,
    tier: str = "basic",
    current_user: User = None,
    db: Session = None,
):
    if current_user.role not in ["admin", "ai_engineer"]:
        raise HTTPException(status_code=403)
    if not os.getenv("LIFECYCLE_URL"):
        raise HTTPException(503, "Training controller is not configured")
    if tier not in TIERS or dataset_source != DEMO_BATCH:
        raise HTTPException(400, "Only the approved demo batch and Basic, Pro or VIP are supported")
    verify_project_access(project_id, current_user, db)
    run = lifecycle("train", data_source=dataset_source, project_id=project_id,
                    tier=tier, user=current_user.username)
    return {"status": "queued", "message": run["dag_run_id"]}


def airflow_runs(current_user: User = None):
    if current_user.role not in ["admin", "ai_engineer", "analyst"]:
        raise HTTPException(status_code=403)
    if os.getenv("LIFECYCLE_URL"):
        return [{"dag_run_id": r["dag_run_id"], "state": r["state"],
                 "execution_date": r.get("start_date") or r.get("run_after"),
                 "conf": {"data_source": DEMO_BATCH, "tier": r["conf"].get("tier", "basic"),
                 "run_id": r.get("mlflow_id"), "finished": r.get("end_date")}} for r in lifecycle("runs")]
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
