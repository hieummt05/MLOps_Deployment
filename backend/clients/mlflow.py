"""MLflow REST transport. Metric interpretation remains in services.mlops."""

from clients import http
from core.config import MLFLOW_URL


def model_version(name, version):
    return http.get(
        f"{MLFLOW_URL}/api/2.0/mlflow/model-versions/get",
        params={"name": name, "version": version},
        timeout=5,
    ).json()


def run(run_id):
    return http.get(
        f"{MLFLOW_URL}/api/2.0/mlflow/runs/get", params={"run_id": run_id}, timeout=5
    ).json()


def versions(name):
    return http.get(
        f"{MLFLOW_URL}/api/2.0/mlflow/model-versions/search",
        params={"filter": f"name='{name}'"},
        timeout=5,
    ).json()


def promote(name, version):
    return http.post(
        f"{MLFLOW_URL}/api/2.0/mlflow/model-versions/transition-stage",
        json={
            "name": name,
            "version": version,
            "stage": "Production",
            "archive_existing_versions": True,
        },
        timeout=5,
    )
