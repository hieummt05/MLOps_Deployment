"""DAG huấn luyện Spotify sentiment.

DAG được kích hoạt từ CI workflow `train-trigger.yaml` mỗi khi `model/train.py`
hoặc `model/dataset/**` thay đổi. Bản thân DAG không train trên worker — nó tạo
một KubernetesPodOperator pod riêng để chạy `python train.py`, pod tự xoá khi
xong (`is_delete_operator_pod=True`).
"""
from __future__ import annotations

from datetime import datetime, timedelta

from airflow import DAG
from airflow.providers.cncf.kubernetes.operators.pod import KubernetesPodOperator
from airflow.providers.cncf.kubernetes.secret import Secret
from kubernetes.client import models as k8s

DEFAULT_ARGS = {
    "owner": "mlops-team",
    "retries": 1,
    "retry_delay": timedelta(minutes=2),
}

# Lưu ý: image tag được CI cập nhật khi `model/train.py` thay đổi.
TRAIN_IMAGE = "172.31.130.58:8083/mlops/model-trainer:latest"

# Tuần 8: dùng MLflow tự dựng + MinIO (S3-compatible).
# Secret `mlflow-s3-credentials` (namespace mlops-sentiment) chứa AWS_ACCESS_KEY_ID + AWS_SECRET_ACCESS_KEY.
s3_key = Secret("env", "AWS_ACCESS_KEY_ID", "mlflow-s3-credentials", "AWS_ACCESS_KEY_ID")
s3_secret = Secret("env", "AWS_SECRET_ACCESS_KEY", "mlflow-s3-credentials", "AWS_SECRET_ACCESS_KEY")

with DAG(
    dag_id="spotify_train",
    description="Train Spotify sentiment trong KubernetesPodOperator",
    default_args=DEFAULT_ARGS,
    start_date=datetime(2026, 4, 1),
    schedule=None,  # Trigger thủ công / qua CLI / Webhook
    catchup=False,
    max_active_runs=1,
    tags=["mlops", "spotify", "training"],
) as dag:
    train = KubernetesPodOperator(
        task_id="train_model",
        name="spotify-train",
        namespace="mlops-sentiment",
        image=TRAIN_IMAGE,
        image_pull_secrets=[k8s.V1LocalObjectReference("harbor-creds")],
        service_account_name="airflow-trainer",
        cmds=["python"],
        arguments=["train.py", "--register"],
        env_vars={
            "MLFLOW_TRACKING_URI": "http://mlflow.mlflow.svc:5000",
            "MLFLOW_EXPERIMENT": "spotify-sentiment",
            "MLFLOW_MODEL_NAME": "spotify-sentiment",
            "MLFLOW_S3_ENDPOINT_URL": "http://minio.mlflow.svc:9000",
            "AWS_DEFAULT_REGION": "us-east-1",
            "DATASET_PATH": "/opt/airflow/dags/dataset/spotify_reviews_raw.csv",
        },
        secrets=[s3_key, s3_secret],
        volumes=[
            k8s.V1Volume(
                name="dataset",
                host_path=k8s.V1HostPathVolumeSource(
                    path="/opt/airflow/dags/dataset", type="DirectoryOrCreate"
                ),
            )
        ],
        volume_mounts=[
            k8s.V1VolumeMount(name="dataset", mount_path="/opt/airflow/dags/dataset", read_only=True)
        ],
        container_resources=k8s.V1ResourceRequirements(
            requests={"cpu": "500m", "memory": "1Gi"},
            limits={"cpu": "2", "memory": "4Gi"},
        ),
        is_delete_operator_pod=True,
        get_logs=True,
        log_events_on_failure=True,
    )
