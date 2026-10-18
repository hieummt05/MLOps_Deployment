"""Mlops workflows; HTTP handling is in api.routes."""

from clients import mlflow as registry_client, pipelines
from repositories import datasets as dataset_repository
from repositories import predictions as prediction_repository

import os
import math
from fastapi import HTTPException
from sqlalchemy.orm import Session
from db.models import User
from core.config import AIRFLOW_AUTH, AIRFLOW_URL, MLFLOW_URL
from clients import http as requests
from services.access import verify_project_access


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
    tier_names = [
        "Sentiment_Basic_Model",
        "Sentiment_Standard_Model",
        "Sentiment_Pro_Model",
        "Sentiment_Premium_Model",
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
    registry_client.promote(model_name, version)
    return {"status": "success"}


def build_deploy(version: str, current_user: User = None):
    if current_user.role not in ["admin", "ai_engineer"]:
        raise HTTPException(status_code=403)
    tk = os.getenv("GITHUB_TOKEN")
    pipelines.dispatch(
        "manual_build_deploy_model_service.yml", {"model_target": version}
    )
    return {"status": "success"}


def get_datasets(project_id: int = None, db: Session = None, current_user: User = None):
    if project_id and project_id != 0:
        verify_project_access(project_id, current_user, db)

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
    tk = os.getenv("GITHUB_TOKEN")

    payload = {
        "ref": "main",
        "inputs": {
            "data_source": dataset_source,
            "project_id": str(project_id),
            "tier": tier,
        },
    }
    print(f"[DEBUG] Triggering GitHub Training with payload: {payload}")

    # Trigger manual_train_v2.yml
    res = pipelines.dispatch("manual_train_v2.yml", payload["inputs"])

    if res.status_code != 204:
        print(f"[ERROR] GitHub Dispatch Failed: {res.status_code} - {res.text}")
        raise HTTPException(
            status_code=res.status_code, detail=f"GitHub Error: {res.text}"
        )

    return {"status": "success", "message": "Pipeline triggered successfully"}


def airflow_runs(current_user: User = None):
    if current_user.role not in ["admin", "ai_engineer", "analyst"]:
        raise HTTPException(status_code=403)
    try:
        return pipelines.airflow_runs()
    except:
        return []


def github_runs(current_user: User = None):
    if current_user.role not in ["admin", "ai_engineer", "analyst"]:
        raise HTTPException(status_code=403)
    tk = os.getenv("GITHUB_TOKEN")
    try:
        # Fetch all runs to allow frontend filtering
        return pipelines.github_runs()
    except:
        return []
