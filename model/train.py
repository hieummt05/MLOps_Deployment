"""Training pipeline cho spotify-sentiment.

DAG Airflow `spotify_train` sẽ chạy script này trong một KubernetesPodOperator.
Dataset đọc từ `/opt/airflow/dags/dataset/spotify_reviews_raw.csv` (mount vào pod
huấn luyện) hoặc đường dẫn truyền qua biến môi trường `DATASET_PATH`.
"""
from __future__ import annotations

import argparse
import logging
import os
import time
from pathlib import Path

import mlflow
import mlflow.sklearn
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("train")

DEFAULT_DATASET = os.getenv(
    "DATASET_PATH",
    "/opt/airflow/dags/dataset/spotify_reviews_raw.csv",
)
MLFLOW_TRACKING_URI = os.getenv("MLFLOW_TRACKING_URI", "http://mlflow.mlflow.svc:5000")
MLFLOW_EXPERIMENT = os.getenv("MLFLOW_EXPERIMENT", "spotify-sentiment")
MLFLOW_MODEL_NAME = os.getenv("MLFLOW_MODEL_NAME", "spotify-sentiment")


def load_dataset(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)
    if "text" not in df.columns or "label" not in df.columns:
        raise ValueError(f"Dataset phải có cột 'text' và 'label', hiện có: {list(df.columns)}")
    df = df.dropna(subset=["text", "label"]).copy()
    df["label"] = df["label"].astype(int)
    log.info("Dataset: %d dòng, phân phối nhãn=%s", len(df), df["label"].value_counts().to_dict())
    return df


def build_pipeline() -> Pipeline:
    return Pipeline([
        ("tfidf", TfidfVectorizer(ngram_range=(1, 2), min_df=2, max_features=50000)),
        ("clf", LogisticRegression(max_iter=2000, C=1.0, n_jobs=-1)),
    ])


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", default=DEFAULT_DATASET)
    parser.add_argument("--register", action="store_true", help="Đăng ký model vào MLflow Registry")
    args = parser.parse_args()

    if not Path(args.dataset).exists():
        raise FileNotFoundError(args.dataset)

    df = load_dataset(args.dataset)
    X_train, X_test, y_train, y_test = train_test_split(
        df["text"].values, df["label"].values, test_size=0.2, random_state=42, stratify=df["label"]
    )

    user = os.getenv("MLFLOW_TRACKING_USERNAME")
    pw = os.getenv("MLFLOW_TRACKING_PASSWORD")
    if user and pw:
        os.environ["MLFLOW_TRACKING_USERNAME"] = user
        os.environ["MLFLOW_TRACKING_PASSWORD"] = pw
    mlflow.set_tracking_uri(MLFLOW_TRACKING_URI)
    mlflow.set_experiment(MLFLOW_EXPERIMENT)

    with mlflow.start_run(run_name=f"train-{int(time.time())}") as run:
        pipe = build_pipeline()
        pipe.fit(X_train, y_train)
        preds = pipe.predict(X_test)

        acc = accuracy_score(y_test, preds)
        f1 = f1_score(y_test, preds, average="macro")
        log.info("acc=%.4f f1_macro=%.4f", acc, f1)

        mlflow.log_params({"model": "tfidf+lr", "ngram": "1-2", "C": 1.0})
        mlflow.log_metrics({"accuracy": acc, "f1_macro": f1, "n_samples": len(df)})

        if args.register:
            mlflow.sklearn.log_model(pipe, artifact_path="model", registered_model_name=MLFLOW_MODEL_NAME)
        else:
            mlflow.sklearn.log_model(pipe, artifact_path="model")
        log.info("Done run_id=%s", run.info.run_id)


if __name__ == "__main__":
    main()
