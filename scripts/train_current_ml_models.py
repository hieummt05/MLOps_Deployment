#!/usr/bin/env python3
"""Train and register classic NLP models for the current English emotion release."""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import os
import time
from pathlib import Path
from typing import Any

import joblib
import mlflow
import mlflow.sklearn
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.naive_bayes import ComplementNB
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("train-current-ml-models")

LABELS = ["anger", "disgust", "fear", "joy", "love", "neutral", "optimism", "sadness", "surprise"]
DEFAULT_DATASET = "deployment/current/artifacts/dataset/english_emotion_train.csv"
DEFAULT_OUT = "deployment/current/artifacts/models"
DEFAULT_REPORT = "docs/reports/english_emotion_model_comparison.md"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_dataset(path: Path, max_samples: int = 0) -> tuple[pd.DataFrame, pd.DataFrame]:
    df = pd.read_csv(path)
    text_col = "cleaned_text" if "cleaned_text" in df.columns else "text"
    if text_col not in df.columns or "label_name" not in df.columns:
        raise ValueError("Dataset must contain cleaned_text/text and label_name columns")
    df = df.dropna(subset=[text_col, "label_name"]).copy()
    df["text_for_model"] = df[text_col].astype(str).str.strip()
    df = df[(df["text_for_model"] != "") & df["label_name"].isin(LABELS)].copy()
    if "source_split" not in df.columns:
        df["source_split"] = "train"
    if max_samples and len(df) > max_samples:
        df = df.sample(max_samples, random_state=42).copy()

    train_df = df[df["source_split"] == "train"].copy()
    eval_df = df[df["source_split"].isin(["validation", "val", "test"])].copy()
    if train_df.empty or eval_df.empty:
        from sklearn.model_selection import train_test_split

        train_df, eval_df = train_test_split(df, test_size=0.2, random_state=42, stratify=df["label_name"])
    return train_df.reset_index(drop=True), eval_df.reset_index(drop=True)


def vectorizer(max_features: int) -> TfidfVectorizer:
    return TfidfVectorizer(
        lowercase=True,
        ngram_range=(1, 2),
        min_df=2,
        max_features=max_features,
        sublinear_tf=True,
        strip_accents="unicode",
    )


def build_models(max_features: int) -> dict[str, dict[str, Any]]:
    return {
        "tfidf_lr": {
            "display_name": "TF-IDF + Logistic Regression",
            "family": "classic-ml",
            "registered_model_name": "english-emotion-tfidf-lr",
            "description": "Balanced Logistic Regression over unigram/bigram TF-IDF features.",
            "pipeline": Pipeline(
                [
                    ("tfidf", vectorizer(max_features)),
                    ("clf", LogisticRegression(max_iter=2000, class_weight="balanced", solver="lbfgs")),
                ]
            ),
        },
        "tfidf_svm": {
            "display_name": "TF-IDF + Linear SVM",
            "family": "classic-ml",
            "registered_model_name": "english-emotion-tfidf-svm",
            "description": "Calibrated LinearSVC over unigram/bigram TF-IDF features.",
            "pipeline": Pipeline(
                [
                    ("tfidf", vectorizer(max_features)),
                    (
                        "clf",
                        CalibratedClassifierCV(
                            estimator=LinearSVC(class_weight="balanced", dual="auto", max_iter=5000),
                            method="sigmoid",
                            cv=2,
                        ),
                    ),
                ]
            ),
        },
        "tfidf_nb": {
            "display_name": "TF-IDF + Complement Naive Bayes",
            "family": "classic-ml",
            "registered_model_name": "english-emotion-tfidf-nb",
            "description": "ComplementNB baseline for imbalanced multi-class emotion text.",
            "pipeline": Pipeline(
                [
                    ("tfidf", vectorizer(max_features)),
                    ("clf", ComplementNB(alpha=0.5)),
                ]
            ),
        },
    }


def evaluate(model: Pipeline, x_eval: list[str], y_eval: list[str]) -> dict[str, Any]:
    y_pred = model.predict(x_eval)
    report = classification_report(y_eval, y_pred, labels=LABELS, output_dict=True, zero_division=0)
    metrics: dict[str, Any] = {
        "accuracy": float(accuracy_score(y_eval, y_pred)),
        "micro_f1": float(f1_score(y_eval, y_pred, average="micro")),
        "macro_f1": float(f1_score(y_eval, y_pred, average="macro")),
        "weighted_f1": float(f1_score(y_eval, y_pred, average="weighted")),
        "per_class_f1": {label: float(report[label]["f1-score"]) for label in LABELS if label in report},
        "classification_report": report,
        "confusion_matrix": confusion_matrix(y_eval, y_pred, labels=LABELS).tolist(),
    }
    return metrics


def load_dl_row(current_release_path: Path) -> dict[str, Any]:
    release = json.loads(current_release_path.read_text(encoding="utf-8")) if current_release_path.exists() else {}
    metrics = release.get("metrics") or {}
    return {
        "key": "roberta",
        "display_name": "RoBERTa fine-tuned",
        "family": "deep-learning",
        "registered_model_name": release.get("model_name", "english-emotion-roberta"),
        "description": "Current transformer model already promoted in deployment/current.",
        "artifact_path": "__current__",
        "metrics": metrics,
        "train_size": metrics.get("train_size"),
        "eval_size": metrics.get("eval_size"),
        "model_uri": release.get("model_uri", metrics.get("model_uri", "")),
        "model_version": release.get("model_version", ""),
    }


def write_comparison(path: Path, rows: list[dict[str, Any]], dataset_path: Path, dataset_sha: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    ordered = sorted(rows, key=lambda item: float((item.get("metrics") or {}).get("macro_f1") or 0), reverse=True)
    lines = [
        "# So sanh 4 model English Emotion",
        "",
        f"- Dataset: `{dataset_path}`",
        f"- Dataset SHA256: `{dataset_sha}`",
        "- Evaluation split: `validation + test` neu dataset co `source_split`, cung cach voi release RoBERTa hien tai.",
        "",
        "| Rank | Model | Type | Registered MLflow name | Accuracy | Macro-F1 | Weighted-F1 | Train rows | Eval rows | Ghi chu |",
        "|---:|---|---|---|---:|---:|---:|---:|---:|---|",
    ]
    for rank, row in enumerate(ordered, start=1):
        metrics = row.get("metrics") or {}
        lines.append(
            "| {rank} | `{display}` | {family} | `{registered}` | {acc:.4f} | {macro:.4f} | {weighted:.4f} | {train} | {eval} | {note} |".format(
                rank=rank,
                display=row.get("display_name", row.get("key", "")),
                family=row.get("family", ""),
                registered=row.get("registered_model_name", ""),
                acc=float(metrics.get("accuracy") or 0),
                macro=float(metrics.get("macro_f1") or 0),
                weighted=float(metrics.get("weighted_f1") or 0),
                train=row.get("train_size") or metrics.get("train_size") or "",
                eval=row.get("eval_size") or metrics.get("eval_size") or "",
                note=row.get("description", ""),
            )
        )
    lines.extend(
        [
            "",
            "## Nhan xet nhanh",
            "",
            "- RoBERTa la model DL manh nhat cho ngu canh/nghia cau, doi lai image nang va infer cham hon.",
            "- Logistic Regression va Linear SVM la hai baseline NLP rat gan bai toan phan loai cam xuc: de giai thich, train nhanh, phu hop CI/CD.",
            "- Complement Naive Bayes la baseline nhe nhat, huu ich lam model doi chieu khi dataset moi duoc upload.",
            "- Frontend hien co the chon 1 trong 4 model; model-service load tat ca artifact tu `deployment/current`.",
            "",
        ]
    )
    path.write_text("\n".join(lines), encoding="utf-8")


def write_catalog(path: Path, rows: list[dict[str, Any]]) -> None:
    catalog_rows = []
    for row in rows:
        catalog_rows.append(
            {
                "key": row["key"],
                "display_name": row["display_name"],
                "family": row["family"],
                "registered_model_name": row.get("registered_model_name", ""),
                "description": row.get("description", ""),
                "artifact_path": row["artifact_path"],
                "metrics": {
                    key: (row.get("metrics") or {}).get(key)
                    for key in ("accuracy", "micro_f1", "macro_f1", "weighted_f1")
                },
                "train_size": row.get("train_size") or (row.get("metrics") or {}).get("train_size"),
                "eval_size": row.get("eval_size") or (row.get("metrics") or {}).get("eval_size"),
                "model_uri": row.get("model_uri", ""),
                "model_version": row.get("model_version", ""),
            }
        )
    payload = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "default_model_key": "roberta",
        "models": catalog_rows,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")


def log_to_mlflow(
    model: Pipeline,
    model_key: str,
    spec: dict[str, Any],
    metrics: dict[str, Any],
    dataset_path: Path,
    dataset_sha: str,
    promote_alias: str,
) -> tuple[str, str]:
    mlflow.log_params(
        {
            "model_key": model_key,
            "model_family": spec["family"],
            "dataset": str(dataset_path),
            "dataset_sha256": dataset_sha,
            "vectorizer": "tfidf_unigram_bigram",
        }
    )
    mlflow.log_metrics({key: float(metrics[key]) for key in ("accuracy", "micro_f1", "macro_f1", "weighted_f1")})
    mlflow.log_dict(metrics["classification_report"], "classification_report.json")
    mlflow.log_dict({"labels": LABELS, "matrix": metrics["confusion_matrix"]}, "confusion_matrix.json")
    info = mlflow.sklearn.log_model(
        model,
        artifact_path="model",
        registered_model_name=spec["registered_model_name"],
        input_example=pd.DataFrame({"text": ["I love this app but the update is frustrating."]}),
    )
    version = ""
    if promote_alias:
        client = mlflow.tracking.MlflowClient()
        versions = client.search_model_versions(f"name = '{spec['registered_model_name']}' and run_id = '{mlflow.active_run().info.run_id}'")
        if versions:
            selected = sorted(versions, key=lambda item: int(item.version))[-1]
            version = str(selected.version)
            try:
                client.set_registered_model_alias(spec["registered_model_name"], promote_alias, version)
            except Exception as exc:
                log.warning("Could not set alias %s for %s: %s", promote_alias, spec["registered_model_name"], exc)
    return getattr(info, "model_uri", ""), version


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", default=DEFAULT_DATASET)
    parser.add_argument("--output-dir", default=DEFAULT_OUT)
    parser.add_argument("--catalog-out", default="deployment/current/model_catalog.json")
    parser.add_argument("--metrics-out", default="deployment/current/artifacts/models/metrics.json")
    parser.add_argument("--comparison-out", default=DEFAULT_REPORT)
    parser.add_argument("--current-release", default="deployment/current/release.json")
    parser.add_argument("--max-features", type=int, default=50000)
    parser.add_argument("--max-samples", type=int, default=0)
    parser.add_argument("--mlflow-tracking-uri", default=os.getenv("MLFLOW_TRACKING_URI", "http://localhost:5000"))
    parser.add_argument("--mlflow-experiment", default=os.getenv("MLFLOW_EXPERIMENT", "english-emotion-mlops"))
    parser.add_argument("--register", action="store_true", help="Log and register the 3 ML models to MLflow.")
    parser.add_argument("--promote-alias", default="candidate")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    dataset_path = Path(args.dataset)
    output_dir = Path(args.output_dir)
    dataset_sha = sha256_file(dataset_path)
    train_df, eval_df = load_dataset(dataset_path, args.max_samples)
    x_train = train_df["text_for_model"].tolist()
    y_train = train_df["label_name"].tolist()
    x_eval = eval_df["text_for_model"].tolist()
    y_eval = eval_df["label_name"].tolist()

    output_dir.mkdir(parents=True, exist_ok=True)
    rows = [load_dl_row(Path(args.current_release))]
    model_specs = build_models(args.max_features)

    if args.register:
        mlflow.set_tracking_uri(args.mlflow_tracking_uri)
        mlflow.set_experiment(args.mlflow_experiment)

    for model_key, spec in model_specs.items():
        log.info("Training %s on %d rows; evaluating on %d rows", model_key, len(train_df), len(eval_df))
        model: Pipeline = spec["pipeline"]
        model.fit(x_train, y_train)
        metrics = evaluate(model, x_eval, y_eval)
        model_dir = output_dir / model_key
        model_dir.mkdir(parents=True, exist_ok=True)
        model_path = model_dir / "model.joblib"
        joblib.dump(model, model_path)

        model_uri = ""
        model_version = ""
        if args.register:
            with mlflow.start_run(run_name=f"{model_key}-{int(time.time())}"):
                model_uri, model_version = log_to_mlflow(
                    model,
                    model_key,
                    spec,
                    metrics,
                    dataset_path,
                    dataset_sha,
                    args.promote_alias,
                )

        row = {
            "key": model_key,
            "display_name": spec["display_name"],
            "family": spec["family"],
            "registered_model_name": spec["registered_model_name"],
            "description": spec["description"],
            "artifact_path": f"{model_key}/model.joblib",
            "metrics": metrics,
            "train_size": len(train_df),
            "eval_size": len(eval_df),
            "model_uri": model_uri,
            "model_version": model_version,
            "local_path": str(model_path),
        }
        rows.append(row)
        log.info("%s macro_f1=%.4f accuracy=%.4f", model_key, metrics["macro_f1"], metrics["accuracy"])

    metrics_out = Path(args.metrics_out)
    metrics_out.parent.mkdir(parents=True, exist_ok=True)
    metrics_out.write_text(json.dumps({"dataset_sha256": dataset_sha, "models": rows}, indent=2, ensure_ascii=False), encoding="utf-8")
    write_catalog(Path(args.catalog_out), rows)
    write_comparison(Path(args.comparison_out), rows, dataset_path, dataset_sha)
    log.info("Catalog: %s", args.catalog_out)
    log.info("Comparison: %s", args.comparison_out)


if __name__ == "__main__":
    main()
