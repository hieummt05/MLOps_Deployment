"""Airflow DAG for English emotion RoBERTa training.

The filename is kept for backward compatibility with existing CI copy logic,
but the DAG id and task names now follow the active English Emotion MLOps
direction.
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

TRAIN_IMAGE = "172.31.130.58:8083/mlops/model-trainer:latest"

s3_key = Secret("env", "AWS_ACCESS_KEY_ID", "mlflow-s3-credentials", "AWS_ACCESS_KEY_ID")
s3_secret = Secret("env", "AWS_SECRET_ACCESS_KEY", "mlflow-s3-credentials", "AWS_SECRET_ACCESS_KEY")

with DAG(
    dag_id="english_emotion_train",
    description="Fine-tune RoBERTa for English comment emotion analysis",
    default_args=DEFAULT_ARGS,
    start_date=datetime(2026, 5, 1),
    schedule=None,
    catchup=False,
    max_active_runs=1,
    tags=["mlops", "nlp", "emotion", "roberta"],
) as dag:
    train = KubernetesPodOperator(
        task_id="train_roberta",
        name="english-emotion-train",
        namespace="mlops-sentiment",
        image=TRAIN_IMAGE,
        image_pull_secrets=[k8s.V1LocalObjectReference("harbor-creds")],
        service_account_name="airflow-trainer",
        cmds=["python"],
        arguments=["train.py", "--register"],
        env_vars={
            "MLFLOW_TRACKING_URI": "http://mlflow.mlflow.svc:5000",
            "MLFLOW_EXPERIMENT": "english-emotion-mlops",
            "MLFLOW_MODEL_NAME": "english-emotion-roberta",
            "MLFLOW_S3_ENDPOINT_URL": "http://minio.mlflow.svc:9000",
            "AWS_DEFAULT_REGION": "us-east-1",
            "DATASET_PATH": "/opt/airflow/dags/dataset/english_emotion_train.csv",
            "MODEL_FAMILY": "roberta",
            "BASE_MODEL": "roberta-base",
            "BATCH_SIZE": "4",
            "EVAL_BATCH_SIZE": "8",
            "GRADIENT_ACCUMULATION_STEPS": "4",
            "MAX_LENGTH": "160",
            "FP16": "true",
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
            requests={"cpu": "1", "memory": "4Gi", "nvidia.com/gpu": "1"},
            limits={"cpu": "4", "memory": "8Gi", "nvidia.com/gpu": "1"},
        ),
        is_delete_operator_pod=True,
        get_logs=True,
        log_events_on_failure=True,
    )
