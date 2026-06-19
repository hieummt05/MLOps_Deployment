"""Continuous Training DAG (self-contained, local k3d).

Trains a tiered sentiment model from the in-cluster MongoDB
(`sentiment_db.training_datasets` + HITL-corrected rows in
`predictions_log.sentiment_corrected`) and registers it to the in-cluster
MLflow. No external repo clone or DagsHub access is required: the training
code is baked into the trainer image and data lives in MongoDB.
"""

from airflow import DAG
from airflow.providers.cncf.kubernetes.operators.pod import KubernetesPodOperator
from kubernetes.client import models as k8s
from datetime import datetime, timedelta

default_args = {
    'owner': 'Data-Platform',
    'retries': 1,
    'retry_delay': timedelta(minutes=5),
}

TRAINER_IMAGE = "localhost:30002/mlops/sentiment-trainer:local"

with DAG(
    dag_id='spotify_sentiment_train_k8s_native',
    default_args=default_args,
    schedule='@weekly',
    start_date=datetime(2026, 4, 1),
    catchup=False,
    max_active_runs=1,
    tags=['production', 'analytics', 'model-retraining', 'continuous-training'],
) as dag:

    training_task = KubernetesPodOperator(
        task_id="model_training_pipeline",
        name="sentiment-analysis-training",
        namespace="airflow",

        image=TRAINER_IMAGE,
        image_pull_policy="Always",
        image_pull_secrets=[k8s.V1LocalObjectReference("harbor-secret")],

        # Code is baked into the image at /app/train.py
        cmds=["python", "/app/train.py"],

        env_vars=[
            k8s.V1EnvVar(name="MLFLOW_TRACKING_URI", value="http://mlflow.mlops-sentiment.svc.cluster.local:5000"),
            # Non-http DATA_SOURCE -> train.py reads MongoDB (training_datasets
            # + HITL-corrected predictions_log), closing the HITL -> CT loop.
            k8s.V1EnvVar(name="DATA_SOURCE", value="{{ dag_run.conf.get('data_source', 'mongodb') }}"),
            k8s.V1EnvVar(name="MODEL_TIER", value="{{ dag_run.conf.get('tier', 'basic') }}"),
            k8s.V1EnvVar(name="PROJECT_ID", value="{{ dag_run.conf.get('project_id', 'default') }}"),
            k8s.V1EnvVar(name="MONGO_URL", value="mongodb://mongodb.mlops-sentiment.svc.cluster.local:27017"),
        ],

        container_resources=k8s.V1ResourceRequirements(
            requests={"cpu": "500m", "memory": "1Gi"},
            limits={"cpu": "2000m", "memory": "3Gi"},
        ),
        get_logs=True,
        in_cluster=True,
        is_delete_operator_pod=True,
    )

    training_task
