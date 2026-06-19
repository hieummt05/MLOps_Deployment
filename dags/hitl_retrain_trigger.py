"""HITL -> Continuous Training trigger DAG.

Closes the human-in-the-loop loop: auditors correct predictions in the UI,
which the backend writes to MongoDB `predictions_log.sentiment_corrected`.
This DAG runs hourly, counts NEW corrections since the last retrain (tracked
in `sentiment_db.ct_state`), and - only when new corrections exist - retrains
the model (train.py merges those corrected rows automatically) and advances
the marker. When there are no new corrections it exits cheaply, so it is safe
to leave unpaused on a small cluster.

The check + retrain run in a single KubernetesPodOperator using the trainer
image (which already has pymongo + the training code baked in), so no extra
dependencies are added to the Airflow images.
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
MIN_NEW_CORRECTIONS = 1  # retrain when at least this many new corrections appear

# Runs inside the trainer pod: gate retraining on new HITL corrections.
HITL_GATE_AND_TRAIN = r'''
import os, subprocess
from pymongo import MongoClient

client = MongoClient(os.environ["MONGO_URL"])
db = client["sentiment_db"]

total = db.predictions_log.count_documents({"sentiment_corrected": {"$exists": True}})
state = db.ct_state.find_one({"_id": "hitl"}) or {"last": 0}
last = int(state.get("last", 0))
new = total - last
threshold = int(os.environ.get("MIN_NEW_CORRECTIONS", "1"))

print(f"[HITL gate] total_corrections={total} last_retrained_at={last} new={new} threshold={threshold}", flush=True)

if new < threshold:
    print("[HITL gate] no new corrections -> skipping retrain", flush=True)
    raise SystemExit(0)

print("[HITL gate] new corrections found -> launching retrain", flush=True)
rc = subprocess.call(["python", "/app/train.py"])
if rc != 0:
    raise SystemExit(rc)

db.ct_state.update_one({"_id": "hitl"}, {"$set": {"last": total}}, upsert=True)
print(f"[HITL gate] retrain complete, marker advanced to {total}", flush=True)
'''

with DAG(
    dag_id='hitl_retrain_trigger',
    default_args=default_args,
    schedule='@hourly',
    start_date=datetime(2026, 4, 1),
    catchup=False,
    max_active_runs=1,
    tags=['hitl', 'continuous-training', 'feedback-loop'],
) as dag:

    hitl_gate = KubernetesPodOperator(
        task_id="check_corrections_and_retrain",
        name="hitl-retrain",
        namespace="airflow",
        image=TRAINER_IMAGE,
        image_pull_policy="IfNotPresent",
        image_pull_secrets=[k8s.V1LocalObjectReference("harbor-secret")],
        cmds=["python", "-c", HITL_GATE_AND_TRAIN],
        env_vars=[
            k8s.V1EnvVar(name="MLFLOW_TRACKING_URI", value="http://mlflow.mlops-sentiment.svc.cluster.local:5000"),
            k8s.V1EnvVar(name="DATA_SOURCE", value="mongodb"),
            k8s.V1EnvVar(name="MODEL_TIER", value="basic"),
            k8s.V1EnvVar(name="MONGO_URL", value="mongodb://mongodb.mlops-sentiment.svc.cluster.local:27017"),
            k8s.V1EnvVar(name="MIN_NEW_CORRECTIONS", value=str(MIN_NEW_CORRECTIONS)),
        ],
        container_resources=k8s.V1ResourceRequirements(
            requests={"cpu": "500m", "memory": "1Gi"},
            limits={"cpu": "2000m", "memory": "3Gi"},
        ),
        get_logs=True,
        in_cluster=True,
        is_delete_operator_pod=True,
    )

    hitl_gate
