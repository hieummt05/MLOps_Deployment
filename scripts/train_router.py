#!/usr/bin/env python3
"""Train the difficulty router (Pha 2) and register it to MLflow.

Input: oracle csv (text, oracle_tier) from gen_router_oracle.py.
Model: TF-IDF + LogisticRegression Pipeline (raw text in -> tier out), same
family/shape as the Basic tier so the serving image loads it unchanged.
Registers as `Sentiment_Router_Model` and promotes the new version to Production.

IMPORTANT — version pinning (serving compatibility):
  Run from the host `.mlops-venv` (MLflow 2.x client; the in-cluster server is
  2.17.2 and 404s on the MLflow 3.x logged-models API) against the MLflow
  NodePort, e.g.:
    MLFLOW_TRACKING_URI=http://localhost:30050 ROUTER_ORACLE=... \
        .mlops-venv/bin/python scripts/train_router.py
  Train with scikit-learn==1.7.2 to MATCH the serving pods: sklearn>=1.8 removed
  LogisticRegression.multi_class, which breaks predict in the 1.7.2 serving image.
Env: ROUTER_ORACLE (default /tmp/router_oracle.csv), ROUTER_CAP (default 500)
"""
import os
import pandas as pd
import mlflow
import mlflow.sklearn
from sklearn.pipeline import Pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, f1_score, classification_report
from mlflow.tracking import MlflowClient

ORACLE = os.getenv("ROUTER_ORACLE", "/tmp/router_oracle.csv")
MODEL_NAME = "Sentiment_Router_Model"
# Most comments are easy -> oracle is dominated by 'basic'. Cap the majority
# class so the router can still learn the minority (harder) tiers instead of
# collapsing to always-basic. class_weight='balanced' handles the rest.
CAP = int(os.getenv("ROUTER_CAP", "500"))

df = pd.read_csv(ORACLE)
df = df.dropna(subset=["text", "oracle_tier"])
print("oracle rows:", len(df))
print("raw tier distribution:\n", df["oracle_tier"].value_counts().to_string())
df = df.groupby("oracle_tier", group_keys=False).apply(
    lambda g: g.sample(min(len(g), CAP), random_state=42)).reset_index(drop=True)
print(f"after cap={CAP}:\n", df["oracle_tier"].value_counts().to_string())

X_train, X_test, y_train, y_test = train_test_split(
    df["text"].astype(str), df["oracle_tier"].astype(str),
    test_size=0.2, random_state=42,
    stratify=df["oracle_tier"] if df["oracle_tier"].value_counts().min() >= 2 else None,
)

pipe = Pipeline([
    ("tfidf", TfidfVectorizer(ngram_range=(1, 2), min_df=2, max_features=20000, sublinear_tf=True)),
    ("clf", LogisticRegression(max_iter=1000, class_weight="balanced", C=2.0)),
])
pipe.fit(X_train, y_train)

pred = pipe.predict(X_test)
acc = accuracy_score(y_test, pred)
f1m = f1_score(y_test, pred, average="macro")
print(f"router accuracy={acc:.4f}  macro_f1={f1m:.4f}")
print(classification_report(y_test, pred))

mlflow.set_tracking_uri(os.getenv("MLFLOW_TRACKING_URI"))
mlflow.set_experiment("difficulty_router")
with mlflow.start_run(run_name="router_tfidf_logreg") as run:
    mlflow.log_params({"model": "tfidf+logreg", "ngram": "1-2", "C": 2.0, "n_oracle": len(df)})
    mlflow.log_metrics({"accuracy": acc, "macro_f1": f1m})
    mlflow.sklearn.log_model(pipe, "model", registered_model_name=MODEL_NAME)
    print("logged run:", run.info.run_id)

# Promote the newest version to Production so the serving pod loads it.
client = MlflowClient()
latest = max(client.search_model_versions(f"name='{MODEL_NAME}'"), key=lambda v: int(v.version))
client.transition_model_version_stage(MODEL_NAME, latest.version, "Production",
                                      archive_existing_versions=True)
print(f"promoted {MODEL_NAME} v{latest.version} -> Production")
