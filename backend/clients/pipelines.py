"""GitHub/Airflow transport; these calls are mocked in automated tests."""

import base64
import os
from clients import http
from core.config import AIRFLOW_URL, AIRFLOW_AUTH

GITHUB_API = (
    "https://api.github.com/repos/JasonNguyen2135/Spotify-Sentiment-MLOps/actions"
)


def dispatch(workflow, inputs):
    return http.post(
        f"{GITHUB_API}/workflows/{workflow}/dispatches",
        json={"ref": "main", "inputs": inputs},
        headers={
            "Authorization": f"token {os.getenv('GITHUB_TOKEN')}",
            "Accept": "application/vnd.github.v3+json",
        },
        timeout=10,
    )


def github_runs():
    return (
        http.get(
            f"{GITHUB_API}/runs",
            headers={"Authorization": f"token {os.getenv('GITHUB_TOKEN')}"},
            params={"per_page": 50},
            timeout=5,
        )
        .json()
        .get("workflow_runs", [])
    )


def airflow_runs():
    if not AIRFLOW_AUTH.strip() or ":" not in AIRFLOW_AUTH:
        raise RuntimeError("AIRFLOW_AUTH is not configured")
    auth = base64.b64encode(AIRFLOW_AUTH.encode()).decode()
    return (
        http.get(
            f"{AIRFLOW_URL}/api/v1/dags/spotify_sentiment_train_k8s_native/dagRuns",
            headers={"Authorization": f"Basic {auth}"},
            timeout=5,
        )
        .json()
        .get("dag_runs", [])
    )
