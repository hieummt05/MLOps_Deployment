#!/usr/bin/env python3
"""Log existing experiment outputs (metrics, predictions, model files) to MLflow."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import mlflow


MODEL_SPECS = [
    {
        "model_name": "tfidf_lr",
        "task": "sentiment",
        "metrics": "reports/baselines/sentiment_metrics.json",
        "predictions": "reports/baselines/sentiment_predictions.csv",
        "model_dir": "models/baselines/sentiment",
        "report_md": "reports/baselines/tfidf_lr_report.md",
        "family": "baseline_classical",
    },
    {
        "model_name": "tfidf_lr",
        "task": "user_need",
        "metrics": "reports/baselines/user_need_metrics.json",
        "predictions": "reports/baselines/user_need_predictions.csv",
        "model_dir": "models/baselines/user_need",
        "report_md": "reports/baselines/tfidf_lr_report.md",
        "family": "baseline_classical",
    },
    {
        "model_name": "tfidf_svm",
        "task": "sentiment",
        "metrics": "reports/baselines_svm/sentiment_metrics.json",
        "predictions": "reports/baselines_svm/sentiment_predictions.csv",
        "model_dir": "models/baselines_svm/sentiment",
        "report_md": "reports/baselines_svm/tfidf_svm_report.md",
        "family": "baseline_classical",
    },
    {
        "model_name": "tfidf_svm",
        "task": "user_need",
        "metrics": "reports/baselines_svm/user_need_metrics.json",
        "predictions": "reports/baselines_svm/user_need_predictions.csv",
        "model_dir": "models/baselines_svm/user_need",
        "report_md": "reports/baselines_svm/tfidf_svm_report.md",
        "family": "baseline_classical",
    },
]


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def log_one_spec(root: Path, spec: dict, experiment_name: str) -> None:
    metrics_path = root / spec["metrics"]
    predictions_path = root / spec["predictions"]
    model_dir = root / spec["model_dir"]
    report_md = root / spec["report_md"]

    if not metrics_path.exists():
        print(f"skip {spec['model_name']} {spec['task']}: missing metrics")
        return

    data = load_json(metrics_path)
    mlflow.set_experiment(experiment_name)

    run_name = f"{spec['model_name']}_{spec['task']}"
    with mlflow.start_run(run_name=run_name):
        mlflow.set_tags(
            {
                "model_name": spec["model_name"],
                "task": spec["task"],
                "family": spec["family"],
                "source_metrics": str(metrics_path),
            }
        )

        mlflow.log_params(
            {
                "task": spec["task"],
                "model_name": spec["model_name"],
                "family": spec["family"],
                "train_size": data.get("train_size"),
                "val_size": data.get("val_size"),
                "test_size": data.get("test_size"),
            }
        )

        if data.get("label_counts"):
            for label, count in data["label_counts"].items():
                mlflow.log_param(f"label_count__{label}", count)
        if data.get("removed_labels"):
            for label, count in data["removed_labels"].items():
                mlflow.log_param(f"removed_label__{label}", count)

        for metric_name in ("accuracy", "macro_f1", "weighted_f1", "best_val_accuracy", "best_val_macro_f1"):
            value = data.get(metric_name)
            if isinstance(value, (int, float)):
                mlflow.log_metric(metric_name, value)

        history = data.get("history", [])
        for row in history:
            step = int(row.get("epoch", 0))
            for key, value in row.items():
                if key == "epoch":
                    continue
                if isinstance(value, (int, float)):
                    mlflow.log_metric(key, value, step=step)

        if metrics_path.exists():
            mlflow.log_artifact(str(metrics_path), artifact_path="metrics")
        if predictions_path.exists():
            mlflow.log_artifact(str(predictions_path), artifact_path="predictions")
        if report_md.exists():
            mlflow.log_artifact(str(report_md), artifact_path="reports")
        if model_dir.exists():
            mlflow.log_artifacts(str(model_dir), artifact_path="model_files")

        print(f"logged {run_name}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--project-root",
        default=".",
        help="Project root containing reports/ and models/ directories.",
    )
    parser.add_argument(
        "--tracking-uri",
        default="sqlite:///mlflow.db",
        help="MLflow tracking URI. Example: sqlite:///mlflow.db or http://127.0.0.1:8080",
    )
    parser.add_argument(
        "--experiment",
        default="momo-comment-analysis",
        help="MLflow experiment name.",
    )
    parser.add_argument(
        "--model-name",
        action="append",
        default=[],
        help="Only log specific model_name values. Repeat this flag to include multiple models.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    root = Path(args.project_root).resolve()
    mlflow.set_tracking_uri(args.tracking_uri)

    print(f"project_root={root}")
    print(f"tracking_uri={args.tracking_uri}")
    print(f"experiment={args.experiment}")

    selected_model_names = set(args.model_name)
    for spec in MODEL_SPECS:
        if selected_model_names and spec["model_name"] not in selected_model_names:
            continue
        log_one_spec(root, spec, args.experiment)


if __name__ == "__main__":
    main()
